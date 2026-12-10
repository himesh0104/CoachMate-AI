import datetime
from typing import Any, Dict, List, Optional

import chess
from fastapi import APIRouter, Body, Depends, HTTPException, Query
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_db
from app.chess.engine import ChessEngine
from app.models.chess_models import Game, GameMove, Mistake
from app.models.player_models import PlayerProfile
from app.models.puzzle_models import Puzzle, PuzzleAttempt, UserPuzzleStats
from app.models.user import User

router = APIRouter()
chess_engine = ChessEngine()


class ValidatePuzzleMoveRequest(BaseModel):
    uci: str
    move_index: int = 0


class ShadowReplayStartRequest(BaseModel):
    mistake_id: Optional[str] = None
    game_id: Optional[str] = None
    ply: Optional[int] = None


class ShadowReplayStepRequest(BaseModel):
    fen: str
    user_uci: str
    plies_completed: int = 0
    max_plies: int = 3


def _serialize_puzzle(puzzle: Puzzle, is_review: bool = False) -> Dict[str, Any]:
    moves = puzzle.moves.split() if puzzle.moves else []
    accepted = puzzle.accepted_moves or ([moves[0]] if moves else [])
    return {
        "id": puzzle.id,
        "fen": puzzle.fen,
        "moves": moves,
        "accepted_moves": accepted,
        "rating": puzzle.rating,
        "themes": puzzle.themes or "",
        "is_user_mistake": bool(puzzle.is_user_mistake),
        "axis_tag": puzzle.axis_tag,
        "source_mistake_id": puzzle.source_mistake_id,
        "is_review": is_review,
    }


def _sm2_update(prev: Optional[PuzzleAttempt], success: bool) -> Dict[str, Any]:
    ease = prev.ease_factor if prev and prev.ease_factor else 2.5
    reps = prev.repetitions if prev and prev.repetitions else 0
    interval = prev.interval_days if prev and prev.interval_days else 1

    if success:
        if reps == 0:
            interval = 1
        elif reps == 1:
            interval = 6
        else:
            interval = int(round(interval * ease))
        reps += 1
        ease = max(1.3, ease + 0.1)
    else:
        reps = 0
        interval = 1
        ease = max(1.3, ease - 0.2)

    next_review = datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(days=interval)
    return {
        "ease_factor": round(ease, 2),
        "repetitions": reps,
        "interval_days": interval,
        "next_review_at": next_review,
    }


@router.get("/daily")
def get_daily_puzzle(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    puzzle = db.query(Puzzle).first()
    if not puzzle:
        raise HTTPException(status_code=404, detail="No puzzles available")
    return _serialize_puzzle(puzzle, is_review=False)


@router.get("/review")
def get_review_puzzle(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    now = datetime.datetime.now(datetime.timezone.utc)
    due_attempt = (
        db.query(PuzzleAttempt)
        .filter(PuzzleAttempt.user_id == current_user.id, PuzzleAttempt.next_review_at <= now)
        .order_by(PuzzleAttempt.next_review_at.asc())
        .first()
    )

    if due_attempt:
        puzzle = db.query(Puzzle).filter(Puzzle.id == due_attempt.puzzle_id).first()
        if puzzle:
            return _serialize_puzzle(puzzle, is_review=True)

    # Prioritize user's own generated mistake puzzles first
    attempted_ids = select(PuzzleAttempt.puzzle_id).where(PuzzleAttempt.user_id == current_user.id)
    own_mistake_puzzle = (
        db.query(Puzzle)
        .filter(Puzzle.owner_user_id == current_user.id, Puzzle.id.notin_(attempted_ids))
        .first()
    )
    if own_mistake_puzzle:
        return _serialize_puzzle(own_mistake_puzzle, is_review=False)

    new_puzzle = db.query(Puzzle).filter(Puzzle.id.notin_(attempted_ids)).first()
    if not new_puzzle:
        new_puzzle = db.query(Puzzle).first()
        if not new_puzzle:
            raise HTTPException(status_code=404, detail="No puzzles available")

    return _serialize_puzzle(new_puzzle, is_review=False)


@router.get("/curriculum")
def get_adaptive_curriculum(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Return personalized SM-2 curriculum prioritized by Chess DNA weakness + user mistakes."""
    now = datetime.datetime.now(datetime.timezone.utc)
    profile = db.query(PlayerProfile).filter(PlayerProfile.user_id == current_user.id).first()
    weakest_axis = "tactical_vision"
    if profile:
        axes = {
            "tactical_vision": profile.tactical_vision_score or 50.0,
            "opening_repertoire": profile.opening_repertoire_score or 50.0,
            "middlegame_strategy": profile.middlegame_strategy_score or 50.0,
            "endgame_conversion": profile.endgame_conversion_score or 50.0,
            "king_safety": profile.king_safety_score or 50.0,
            "time_management": profile.time_management_score or 50.0,
        }
        weakest_axis = min(axes, key=axes.get)

    stats = db.query(UserPuzzleStats).filter(UserPuzzleStats.user_id == current_user.id).first()
    due_count = (
        db.query(PuzzleAttempt)
        .filter(PuzzleAttempt.user_id == current_user.id, PuzzleAttempt.next_review_at <= now)
        .count()
    )
    own_mistake_puzzles = (
        db.query(Puzzle)
        .filter(Puzzle.owner_user_id == current_user.id, Puzzle.is_user_mistake == True)  # noqa: E712
        .limit(10)
        .all()
    )

    # Pick next puzzle via review -> weakest axis -> own mistakes -> general
    next_puzzle = get_review_puzzle(db=db, current_user=current_user)

    return {
        "next_puzzle": next_puzzle,
        "mistake_drills": [_serialize_puzzle(p, is_review=False) for p in own_mistake_puzzles],
        "stats": {
            "puzzle_rating": stats.puzzle_rating if stats else 1200,
            "total_attempts": stats.total_attempts if stats else 0,
            "successful_attempts": stats.successful_attempts if stats else 0,
            "streak_days": stats.streak_days if stats else 0,
            "due_reviews": due_count,
            "weakest_axis": weakest_axis,
        },
    }


@router.post("/{puzzle_id}/validate-move")
def validate_puzzle_move(
    puzzle_id: str,
    payload: ValidatePuzzleMoveRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Validate a puzzle move accepting all MultiPV-verified winning continuations."""
    puzzle = db.query(Puzzle).filter(Puzzle.id == puzzle_id).first()
    if not puzzle:
        raise HTTPException(status_code=404, detail="Puzzle not found")

    moves = puzzle.moves.split() if puzzle.moves else []
    accepted = puzzle.accepted_moves or []

    if payload.move_index == 0 and accepted:
        is_correct = payload.uci in accepted or (moves and payload.uci == moves[0])
    elif payload.move_index < len(moves):
        is_correct = payload.uci == moves[payload.move_index]
    else:
        is_correct = False

    next_opponent_move = None
    if is_correct and payload.move_index + 1 < len(moves):
        next_opponent_move = moves[payload.move_index + 1]

    completed = is_correct and (payload.move_index + 2 >= len(moves) or next_opponent_move is None)
    return {
        "correct": is_correct,
        "completed": completed,
        "opponent_reply": next_opponent_move,
    }


@router.post("/{puzzle_id}/attempt")
def submit_attempt(
    puzzle_id: str,
    success: bool = Query(...),
    time_taken: int = Query(0),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    puzzle = db.query(Puzzle).filter(Puzzle.id == puzzle_id).first()
    if not puzzle:
        raise HTTPException(status_code=404, detail="Puzzle not found")

    prev_attempt = (
        db.query(PuzzleAttempt)
        .filter(PuzzleAttempt.user_id == current_user.id, PuzzleAttempt.puzzle_id == puzzle_id)
        .order_by(PuzzleAttempt.created_at.desc())
        .first()
    )

    sm2 = _sm2_update(prev_attempt, success)
    attempt = PuzzleAttempt(
        user_id=current_user.id,
        puzzle_id=puzzle_id,
        success=success,
        time_taken_seconds=time_taken,
        ease_factor=sm2["ease_factor"],
        repetitions=sm2["repetitions"],
        interval_days=sm2["interval_days"],
        next_review_at=sm2["next_review_at"],
    )
    db.add(attempt)

    stats = db.query(UserPuzzleStats).filter(UserPuzzleStats.user_id == current_user.id).first()
    if not stats:
        stats = UserPuzzleStats(user_id=current_user.id)
        db.add(stats)

    stats.total_attempts = (stats.total_attempts or 0) + 1
    if success:
        stats.successful_attempts = (stats.successful_attempts or 0) + 1
        stats.puzzle_rating = (stats.puzzle_rating or 1200) + 12
        stats.streak_days = (stats.streak_days or 0) + 1
    else:
        stats.puzzle_rating = max(400, (stats.puzzle_rating or 1200) - 10)
        stats.streak_days = 0

    db.commit()
    return {
        "message": "Attempt recorded",
        "new_rating": stats.puzzle_rating,
        "interval_days": sm2["interval_days"],
        "next_review_at": sm2["next_review_at"],
    }


@router.post("/shadow-replay/start")
def start_shadow_replay(
    payload: ShadowReplayStartRequest = Body(default=ShadowReplayStartRequest()),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Load one of the user's own blunder positions so they can spar the continuation against Stockfish."""
    move_obj: Optional[GameMove] = None
    if payload.mistake_id:
        mistake = db.query(Mistake).filter(Mistake.id == payload.mistake_id).first()
        if mistake and mistake.move:
            move_obj = mistake.move
    elif payload.game_id and payload.ply:
        move_obj = (
            db.query(GameMove)
            .filter(GameMove.game_id == payload.game_id, GameMove.ply == payload.ply)
            .first()
        )
    else:
        recent = (
            db.query(Mistake)
            .join(GameMove, Mistake.move_id == GameMove.id)
            .join(Game, GameMove.game_id == Game.id)
            .filter(Game.owner_id == current_user.id, Mistake.type.in_(["blunder", "mistake"]))
            .order_by(Mistake.win_prob_loss.desc())
            .first()
        )
        if recent and recent.move:
            move_obj = recent.move

    if not move_obj:
        # Fallback classic position if no games analyzed yet
        return {
            "fen": "r1bqkb1r/pppp1ppp/2n2n2/4p2Q/2B1P3/8/PPPP1PPP/RNB1K1NR w KQkq - 4 4",
            "orientation": "white",
            "played_san": "d3",
            "best_move_san": "Qxf7#",
            "motifs": ["missed_mate"],
            "max_plies": 3,
        }

    return {
        "mistake_id": move_obj.mistake.id if move_obj.mistake else None,
        "game_id": move_obj.game_id,
        "ply": move_obj.ply,
        "fen": move_obj.fen_before,
        "orientation": "white" if move_obj.color == "w" else "black",
        "played_san": move_obj.san,
        "best_move_san": move_obj.mistake.best_move_san if move_obj.mistake else None,
        "motifs": (move_obj.mistake.tactical_motifs if move_obj.mistake else []) or [],
        "max_plies": 3,
    }


@router.post("/shadow-replay/step")
def step_shadow_replay(
    payload: ShadowReplayStepRequest,
    current_user: User = Depends(get_current_user),
):
    """Evaluate user's sparring move and play Stockfish's strongest reply for Shadow Replay."""
    try:
        cand = chess_engine.evaluate_candidate_move(payload.fen, payload.user_uci, depth=12)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    if cand["win_prob_loss"] > 8.0:
        ref = " ".join(cand.get("refutation_pv_san", [])[:3])
        return {
            "accepted": False,
            "fen": payload.fen,
            "completed": False,
            "plies_completed": payload.plies_completed,
            "feedback": f"{cand['candidate_san']} loses ~{cand['win_prob_loss']}% winning chances (refutation: {ref or 'engine punishes'}). Try finding a cleaner continuation!",
        }

    board = chess.Board(payload.fen)
    board.push(chess.Move.from_uci(payload.user_uci))
    new_plies = payload.plies_completed + 1

    if board.is_game_over() or new_plies >= payload.max_plies:
        return {
            "accepted": True,
            "fen": board.fen(),
            "completed": True,
            "plies_completed": new_plies,
            "opponent_reply_uci": None,
            "opponent_reply_san": None,
            "feedback": f"Excellent! {cand['candidate_san']} holds/converts the critical phase. Shadow Replay mastered!",
        }

    opp_eval = chess_engine.analyze_multipv(board.fen(), depth=12, multipv=1)
    opp_uci = opp_eval.get("best_move")
    opp_san = opp_eval.get("best_move_san")
    if opp_uci:
        board.push(chess.Move.from_uci(opp_uci))

    return {
        "accepted": True,
        "fen": board.fen(),
        "completed": board.is_game_over(),
        "plies_completed": new_plies,
        "opponent_reply_uci": opp_uci,
        "opponent_reply_san": opp_san,
        "feedback": f"Strong move ({cand['candidate_san']})! Opponent replies {opp_san or ''}. Keep converting!",
    }
