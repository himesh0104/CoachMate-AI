import atexit
import io
import logging
import math
import queue
import re
import threading
from contextlib import contextmanager
from typing import Any, Dict, List, Optional

import chess
import chess.engine
import chess.pgn

from app.core.config import settings

logger = logging.getLogger(__name__)

_ACTIVE_POOLS: List["StockfishPool"] = []

CLK_PATTERN = re.compile(r"\[%clk\s+(\d+):(\d+):(\d+(?:\.\d+)?)\]")


def cp_to_win_prob(eval_cp: Optional[int], mate_score: Optional[int], color: str = "w") -> float:
    """
    Convert White-perspective centipawns or mate score to winning probability (0..100)
    from the specified side's perspective ('w' or 'b') using Lichess's logistic formula.
    """
    if mate_score is not None:
        if mate_score == 0:
            white_win = 50.0
        else:
            white_win = 100.0 if mate_score > 0 else 0.0
    elif eval_cp is not None:
        clamped = max(-2000, min(2000, eval_cp))
        white_win = 50.0 + 50.0 * (2.0 / (1.0 + math.exp(-0.00368208 * clamped)) - 1.0)
    else:
        white_win = 50.0

    return round(white_win if color == "w" else (100.0 - white_win), 2)


def parse_clock_seconds(comment: str) -> Optional[int]:
    """Extract remaining clock seconds from a PGN [%clk H:MM:SS] comment."""
    if not comment:
        return None
    match = CLK_PATTERN.search(comment)
    if not match:
        return None
    hours = int(match.group(1))
    minutes = int(match.group(2))
    seconds = float(match.group(3))
    return int(hours * 3600 + minutes * 60 + seconds)


class StockfishPool:
    """Thread-safe pool of persistent Stockfish UCI engine processes."""

    def __init__(self, engine_path: str, pool_size: int = 2):
        self.engine_path = engine_path
        self.pool_size = max(1, pool_size)
        self._pool: queue.Queue[chess.engine.SimpleEngine] = queue.Queue(maxsize=self.pool_size)
        self._created = 0
        self._lock = threading.Lock()

    def _spawn(self) -> chess.engine.SimpleEngine:
        engine = chess.engine.SimpleEngine.popen_uci(self.engine_path)
        try:
            engine.configure({"Threads": 1, "Hash": 32})
        except Exception:
            pass
        return engine

    @contextmanager
    def acquire(self):
        engine = None
        try:
            try:
                engine = self._pool.get_nowait()
            except queue.Empty:
                with self._lock:
                    if self._created < self.pool_size:
                        engine = self._spawn()
                        self._created += 1
                if engine is None:
                    engine = self._pool.get(timeout=30)

            # Health check: if underlying transport closed, respawn
            if getattr(engine, "transport", None) is None:
                engine = self._spawn()
            yield engine
        except Exception:
            if engine is not None:
                try:
                    engine.quit()
                except Exception:
                    pass
                engine = None
            raise
        finally:
            if engine is not None:
                try:
                    self._pool.put_nowait(engine)
                except queue.Full:
                    try:
                        engine.quit()
                    except Exception:
                        pass

    def close_all(self):
        while not self._pool.empty():
            try:
                eng = self._pool.get_nowait()
                eng.quit()
            except Exception:
                pass


class ChessEngine:
    def __init__(self):
        self.engine_path = settings.STOCKFISH_PATH
        self._pool: Optional[StockfishPool] = None
        self._pool_lock = threading.Lock()

    @property
    def pool(self) -> StockfishPool:
        if self._pool is None:
            with self._pool_lock:
                if self._pool is None:
                    self._pool = StockfishPool(
                        self.engine_path,
                        pool_size=getattr(settings, "STOCKFISH_POOL_SIZE", 2),
                    )
                    _ACTIVE_POOLS.append(self._pool)
                    atexit.register(self._pool.close_all)
        return self._pool

    def _format_info(self, board: chess.Board, info: Dict[str, Any]) -> Dict[str, Any]:
        score = info["score"].white()
        mate_score = score.mate() if score.is_mate() else None
        eval_cp = None if score.is_mate() else score.score()

        pv_moves = info.get("pv", [])
        pv_uci = [m.uci() for m in pv_moves]
        pv_san: List[str] = []
        sim = board.copy()
        for m in pv_moves[:8]:
            if m in sim.legal_moves:
                pv_san.append(sim.san(m))
                sim.push(m)
            else:
                break

        best_move_uci = pv_uci[0] if pv_uci else None
        best_move_san = pv_san[0] if pv_san else None

        return {
            "best_move": best_move_uci,
            "best_move_san": best_move_san,
            "evaluation_cp": eval_cp,
            "mate_score": mate_score,
            "win_prob_white": cp_to_win_prob(eval_cp, mate_score, "w"),
            "principal_variation": pv_uci,
            "principal_variation_san": pv_san,
            "depth": info.get("depth"),
        }

    def analyze_multipv(self, fen: str, depth: int = 15, multipv: int = 3) -> Dict[str, Any]:
        """Analyze a position returning top MultiPV candidate lines normalized to White's perspective."""
        board = chess.Board(fen)
        if board.is_game_over():
            outcome = board.outcome()
            eval_cp = 0
            mate_score = None
            if outcome and outcome.winner is not None:
                mate_score = 1 if outcome.winner == chess.WHITE else -1
                eval_cp = 10000 if outcome.winner == chess.WHITE else -10000
            return {
                "fen": fen,
                "best_move": None,
                "best_move_san": None,
                "evaluation_cp": eval_cp,
                "mate_score": mate_score,
                "win_prob_white": cp_to_win_prob(eval_cp, mate_score, "w"),
                "principal_variation": [],
                "principal_variation_san": [],
                "depth": 0,
                "multipv": [],
            }

        with self.pool.acquire() as engine:
            legal_count = board.legal_moves.count()
            actual_multipv = max(1, min(multipv, legal_count))
            infos = engine.analyse(
                board,
                chess.engine.Limit(depth=depth),
                multipv=actual_multipv,
            )
            if isinstance(infos, dict):
                infos = [infos]

            lines = [self._format_info(board, info) for info in infos]
            top = lines[0] if lines else {
                "best_move": None,
                "best_move_san": None,
                "evaluation_cp": 0,
                "mate_score": None,
                "win_prob_white": 50.0,
                "principal_variation": [],
                "principal_variation_san": [],
                "depth": depth,
            }
            return {
                "fen": fen,
                **top,
                "multipv": lines,
            }

    def analyze_position(self, fen: str, depth: int = 16) -> Dict[str, Any]:
        """Analyze a single FEN position using the persistent Stockfish pool."""
        return self.analyze_multipv(fen, depth=depth, multipv=1)

    def evaluate_candidate_move(self, fen: str, candidate_uci: str, depth: int = 14) -> Dict[str, Any]:
        """
        Evaluate a student's candidate move against the best engine move and return
        the refutation PV if the candidate loses advantage.
        """
        board = chess.Board(fen)
        move = chess.Move.from_uci(candidate_uci)
        if move not in board.legal_moves:
            raise ValueError(f"Illegal move {candidate_uci} for FEN {fen}")

        mover = "w" if board.turn == chess.WHITE else "b"
        san = board.san(move)
        baseline = self.analyze_multipv(fen, depth=depth, multipv=3)
        best_win = cp_to_win_prob(baseline["evaluation_cp"], baseline["mate_score"], mover)

        after_board = board.copy()
        after_board.push(move)
        after_eval = self.analyze_multipv(after_board.fen(), depth=depth, multipv=1)
        after_win = cp_to_win_prob(after_eval["evaluation_cp"], after_eval["mate_score"], mover)
        win_loss = round(max(0.0, best_win - after_win), 2)

        # Check if move matches any top MultiPV line within winning threshold
        is_accepted = candidate_uci == baseline.get("best_move") or win_loss <= 4.5

        return {
            "candidate_uci": candidate_uci,
            "candidate_san": san,
            "best_move_uci": baseline.get("best_move"),
            "best_move_san": baseline.get("best_move_san"),
            "win_prob_before": best_win,
            "win_prob_after": after_win,
            "win_prob_loss": win_loss,
            "eval_after_cp": after_eval.get("evaluation_cp"),
            "mate_after": after_eval.get("mate_score"),
            "refutation_pv_uci": after_eval.get("principal_variation", []),
            "refutation_pv_san": after_eval.get("principal_variation_san", []),
            "is_accepted": is_accepted,
        }

    def get_legal_moves(self, fen: str) -> List[str]:
        board = chess.Board(fen)
        return [move.uci() for move in board.legal_moves]

    def validate_move(self, fen: str, uci_move: str) -> bool:
        board = chess.Board(fen)
        try:
            move = chess.Move.from_uci(uci_move)
            return move in board.legal_moves
        except ValueError:
            return False

    def parse_pgn(self, pgn_string: str) -> List[Dict[str, Any]]:
        """Parse a PGN string and extract game metadata, moves, and [%clk] timestamps."""
        games = []
        pgn_io = io.StringIO(pgn_string)

        while True:
            game = chess.pgn.read_game(pgn_io)
            if game is None:
                break

            headers = dict(game.headers)
            moves = []
            board = game.board()
            prev_clocks: Dict[str, Optional[int]] = {"w": None, "b": None}

            node = game
            while node.variations:
                next_node = node.variation(0)
                move = next_node.move
                color = "w" if board.turn == chess.WHITE else "b"
                clk_sec = parse_clock_seconds(next_node.comment)
                time_spent = None
                if clk_sec is not None and prev_clocks[color] is not None:
                    time_spent = max(0, prev_clocks[color] - clk_sec)
                if clk_sec is not None:
                    prev_clocks[color] = clk_sec

                fen_before = board.fen()
                san = board.san(move)
                board.push(move)

                moves.append(
                    {
                        "san": san,
                        "uci": move.uci(),
                        "fen_before": fen_before,
                        "fen_after": board.fen(),
                        "clock_time": clk_sec,
                        "time_spent_sec": time_spent,
                    }
                )
                node = next_node

            if moves:
                games.append(
                    {
                        "headers": headers,
                        "moves": moves,
                        "final_fen": board.fen(),
                    }
                )

        return games
