import asyncio
import logging
import math
from typing import Any, Dict, List, Optional

import chess
from sqlalchemy.orm import Session

from app.analytics.profiler import recompute_player_dna
from app.chess.detectors import analyze_position_signals
from app.chess.engine import ChessEngine, cp_to_win_prob
from app.core.database import SessionLocal
from app.models.chess_models import Game, GameAnalysis, GameMove, Mistake
from app.models.player_models import Repertoire
from app.models.puzzle_models import Puzzle

logger = logging.getLogger(__name__)


class AnalysisProgressBus:
    """Thread-safe in-memory pub/sub for streaming real-time Stockfish game analysis progress over SSE."""

    def __init__(self):
        self._subscribers: Dict[str, List[tuple[asyncio.AbstractEventLoop, asyncio.Queue]]] = {}

    def subscribe(self, game_id: str) -> asyncio.Queue:
        loop = asyncio.get_running_loop()
        q: asyncio.Queue = asyncio.Queue()
        self._subscribers.setdefault(game_id, []).append((loop, q))
        return q

    def unsubscribe(self, game_id: str, q: asyncio.Queue):
        subs = self._subscribers.get(game_id, [])
        self._subscribers[game_id] = [(lp, sub_q) for lp, sub_q in subs if sub_q is not q]

    def publish(self, game_id: str, event: Dict[str, Any]):
        for loop, q in list(self._subscribers.get(game_id, [])):
            try:
                if loop.is_closed():
                    continue
                loop.call_soon_threadsafe(q.put_nowait, event)
            except Exception:
                pass


progress_bus = AnalysisProgressBus()


def _classify_move_quality(win_loss: float, is_best: bool, played_uci: str, best_uci: Optional[str]) -> str:
    if win_loss >= 20.0:
        return "blunder"
    if win_loss >= 10.0:
        return "mistake"
    if win_loss >= 5.0:
        return "inaccuracy"
    if is_best or played_uci == best_uci:
        return "best"
    if win_loss <= 1.5:
        return "great"
    return "good"


def _accuracy_from_win_losses(losses: List[float]) -> float:
    """Compute Lichess-style move accuracy percentage (0..100) from per-move win% losses."""
    if not losses:
        return 100.0
    per_move = [
        max(0.0, min(100.0, 103.1668 * math.exp(-0.04354 * loss) - 3.1669))
        for loss in losses
    ]
    return round(sum(per_move) / len(per_move), 1)


def _axis_for_classification(classification: str) -> str:
    return {
        "tactical": "tactical_vision",
        "opening": "opening_repertoire",
        "strategic": "middlegame_strategy",
        "endgame": "endgame_conversion",
        "king_safety": "king_safety",
        "time_pressure": "time_management",
    }.get(classification, "tactical_vision")


def _create_mistake_puzzle(
    db: Session,
    user_id: str,
    mistake: Mistake,
    fen_before: str,
    multipv_lines: List[Dict[str, Any]],
    motifs: List[str],
    classification: str,
    best_win_prob: float,
):
    """Auto-generate a MultiPV-verified mistake puzzle when the position has a clear tactical/strategic solution."""
    if not multipv_lines:
        return
    top = multipv_lines[0]
    pv_uci = top.get("principal_variation") or []
    if not pv_uci:
        return

    # Accept all MultiPV lines that keep within 4% winning probability of the top move
    accepted_moves: List[str] = []
    for line in multipv_lines:
        line_uci = line.get("best_move")
        if not line_uci:
            continue
        board = chess.Board(fen_before)
        mover = "w" if board.turn == chess.WHITE else "b"
        line_win = cp_to_win_prob(line.get("evaluation_cp"), line.get("mate_score"), mover)
        if abs(best_win_prob - line_win) <= 4.0:
            accepted_moves.append(line_uci)

    if not accepted_moves:
        accepted_moves = [pv_uci[0]]

    existing = db.query(Puzzle).filter(Puzzle.source_mistake_id == mistake.id).first()
    if existing:
        return

    themes = " ".join(motifs) if motifs else classification
    puzzle = Puzzle(
        fen=fen_before,
        moves=" ".join(pv_uci[:5]),
        accepted_moves=list(dict.fromkeys(accepted_moves)),
        rating=1350,
        themes=themes,
        source_mistake_id=mistake.id,
        owner_user_id=user_id,
        is_user_mistake=True,
        axis_tag=_axis_for_classification(classification),
    )
    db.add(puzzle)


def analyze_game_background(db_unused: Optional[Session], game_id: str, depth: int = 12):
    """
    Analyze a complete PGN game using the persistent Stockfish MultiPV pool,
    extracting tactical motifs, [%clk] time pressure, MultiPV puzzles, and 6-axis Chess DNA.
    Uses a fresh SessionLocal so it never depends on a closed FastAPI request session.
    """
    db = SessionLocal()
    logger.info(f"Starting CoachMate analysis for game {game_id}")

    try:
        game = db.query(Game).filter(Game.id == game_id).first()
        if not game:
            logger.error(f"Game {game_id} not found")
            return

        analysis = db.query(GameAnalysis).filter(GameAnalysis.game_id == game_id).first()
        if not analysis:
            analysis = GameAnalysis(game_id=game_id, status="processing", progress=0)
            db.add(analysis)
            db.commit()
        else:
            analysis.status = "processing"
            analysis.progress = 0
            db.commit()

        # Clear any stale moves from an aborted previous run
        db.query(GameMove).filter(GameMove.game_id == game_id).delete()
        db.commit()

        engine = ChessEngine()
        parsed_games = engine.parse_pgn(game.pgn)
        if not parsed_games:
            raise ValueError("No valid game found in PGN")

        parsed_game = parsed_games[0]
        moves = parsed_game["moves"]
        total_moves = len(moves)

        if total_moves == 0:
            analysis.status = "completed"
            analysis.progress = 100
            db.commit()
            return

        # Single-pass analysis: reuse previous post-move evaluation as next move's fen_before eval
        current_eval = engine.analyze_multipv(moves[0]["fen_before"], depth=depth, multipv=3)

        white_cpl_sum = 0.0
        black_cpl_sum = 0.0
        w_moves = 0
        b_moves = 0
        white_win_losses: List[float] = []
        black_win_losses: List[float] = []
        eval_at_ply_24: Optional[float] = None

        for idx, move_data in enumerate(moves):
            ply = idx + 1
            color = "w" if ply % 2 != 0 else "b"
            move_number = (ply + 1) // 2

            eval_before_cp = current_eval.get("evaluation_cp")
            mate_before = current_eval.get("mate_score")
            eval_before_pawns = (eval_before_cp / 100.0) if eval_before_cp is not None else (100.0 if (mate_before or 0) > 0 else -100.0)
            win_prob_before = cp_to_win_prob(eval_before_cp, mate_before, color)

            # Evaluate position AFTER the played move (reused for next ply!)
            next_eval = engine.analyze_multipv(move_data["fen_after"], depth=depth, multipv=3)
            eval_after_cp = next_eval.get("evaluation_cp")
            mate_after = next_eval.get("mate_score")
            eval_after_pawns = (eval_after_cp / 100.0) if eval_after_cp is not None else (100.0 if (mate_after or 0) > 0 else -100.0)
            win_prob_after = cp_to_win_prob(eval_after_cp, mate_after, color)

            win_loss = round(max(0.0, win_prob_before - win_prob_after), 2)
            if color == "w":
                cpl = max(0.0, eval_before_pawns - eval_after_pawns)
                white_cpl_sum += min(cpl, 10.0)
                w_moves += 1
                white_win_losses.append(win_loss)
            else:
                cpl = max(0.0, eval_after_pawns - eval_before_pawns)
                black_cpl_sum += min(cpl, 10.0)
                b_moves += 1
                black_win_losses.append(win_loss)

            if ply == 24:
                eval_at_ply_24 = eval_after_pawns

            clk_sec = move_data.get("clock_time")
            is_pressure = bool(clk_sec is not None and clk_sec < 90)
            best_uci = current_eval.get("best_move")
            quality = _classify_move_quality(win_loss, move_data["uci"] == best_uci, move_data["uci"], best_uci)

            signals = analyze_position_signals(
                fen_before=move_data["fen_before"],
                played_uci=move_data["uci"],
                best_uci=best_uci,
                pv_uci=current_eval.get("principal_variation"),
                ply=ply,
                mate_score_before=mate_before,
                is_time_pressure=is_pressure,
            )

            db_move = GameMove(
                game_id=game_id,
                ply=ply,
                move_number=move_number,
                color=color,
                san=move_data["san"],
                uci=move_data["uci"],
                fen_before=move_data["fen_before"],
                fen_after=move_data["fen_after"],
                clock_time=clk_sec,
                time_spent_sec=move_data.get("time_spent_sec"),
                is_time_pressure=is_pressure,
                phase=signals["phase"],
                evaluation=round(eval_after_pawns, 2),
                mate_score=mate_after,
                win_prob_before=win_prob_before,
                win_prob_after=win_prob_after,
                win_prob_loss=win_loss,
                quality=quality,
                multipv_json=current_eval.get("multipv"),
            )
            db.add(db_move)
            db.flush()

            if quality in ("inaccuracy", "mistake", "blunder"):
                mistake = Mistake(
                    move_id=db_move.id,
                    type=quality,
                    evaluation_before=round(eval_before_pawns, 2),
                    evaluation_after=round(eval_after_pawns, 2),
                    evaluation_loss=round(cpl, 2),
                    win_prob_loss=win_loss,
                    best_move=best_uci or move_data["uci"],
                    best_move_san=current_eval.get("best_move_san") or move_data["san"],
                    principal_variation=current_eval.get("principal_variation"),
                    depth=depth,
                    classification=signals["classification"],
                    sub_classification=signals["sub_classification"],
                    tactical_motifs=signals["tactical_motifs"],
                    positional_flags=signals["positional_flags"],
                    board_annotations=signals["board_annotations"],
                    confidence=0.92 if signals["tactical_motifs"] else 0.75,
                )
                db.add(mistake)
                db.flush()

                if quality in ("mistake", "blunder") and win_loss >= 12.0:
                    _create_mistake_puzzle(
                        db=db,
                        user_id=game.owner_id,
                        mistake=mistake,
                        fen_before=move_data["fen_before"],
                        multipv_lines=current_eval.get("multipv") or [],
                        motifs=signals["tactical_motifs"],
                        classification=signals["classification"],
                        best_win_prob=win_prob_before,
                    )

                if color == "w":
                    if quality == "blunder":
                        analysis.white_blunders += 1
                    elif quality == "mistake":
                        analysis.white_mistakes += 1
                    else:
                        analysis.white_inaccuracies += 1
                else:
                    if quality == "blunder":
                        analysis.black_blunders += 1
                    elif quality == "mistake":
                        analysis.black_mistakes += 1
                    else:
                        analysis.black_inaccuracies += 1

            progress_pct = int((ply / total_moves) * 100)
            analysis.progress = progress_pct
            db.commit()

            progress_bus.publish(
                game_id,
                {"status": "processing", "progress": progress_pct, "ply": ply, "total": total_moves},
            )

            # Advance single-pass state
            current_eval = next_eval

        analysis.white_acpl = int((white_cpl_sum / w_moves) * 100) if w_moves > 0 else 0
        analysis.black_acpl = int((black_cpl_sum / b_moves) * 100) if b_moves > 0 else 0
        analysis.white_accuracy = _accuracy_from_win_losses(white_win_losses)
        analysis.black_accuracy = _accuracy_from_win_losses(black_win_losses)
        analysis.status = "completed"
        analysis.progress = 100
        game.accuracy = analysis.white_accuracy
        db.commit()

        # Update ECO Opening Repertoire
        eco = game.opening_code or parsed_game["headers"].get("ECO")
        opening_title = game.opening_name or parsed_game["headers"].get("Opening") or eco
        if eco:
            rep = (
                db.query(Repertoire)
                .filter(Repertoire.user_id == game.owner_id, Repertoire.eco_code == eco)
                .first()
            )
            if not rep:
                rep = Repertoire(
                    user_id=game.owner_id,
                    color="w",
                    eco_code=eco,
                    opening_name=opening_title or eco,
                    games_played=0,
                    average_performance=0.0,
                    average_eval_after_12=0.0,
                    collapse_rate=0.0,
                )
                db.add(rep)
            n = rep.games_played or 0
            rep.games_played = n + 1
            rep.average_performance = round(((rep.average_performance or 0.0) * n + analysis.white_accuracy) / (n + 1), 1)
            if eval_at_ply_24 is not None:
                rep.average_eval_after_12 = round(((rep.average_eval_after_12 or 0.0) * n + eval_at_ply_24) / (n + 1), 2)
                collapsed = 1.0 if eval_at_ply_24 <= -2.0 else 0.0
                rep.collapse_rate = round(((rep.collapse_rate or 0.0) * n + collapsed) / (n + 1), 2)
            db.commit()

        # Recompute 6-axis Cognitive Chess DNA + Scikit-Learn behavioral clusters
        recompute_player_dna(db, game.owner_id)
        progress_bus.publish(game_id, {"status": "completed", "progress": 100})
        logger.info(f"CoachMate analysis complete for game {game_id}")

    except Exception as exc:
        logger.error(f"Analysis failed for game {game_id}: {exc}")
        try:
            analysis = db.query(GameAnalysis).filter(GameAnalysis.game_id == game_id).first()
            if analysis:
                analysis.status = "failed"
                db.commit()
            progress_bus.publish(game_id, {"status": "failed", "error": str(exc)})
        except Exception:
            pass
    finally:
        db.close()
