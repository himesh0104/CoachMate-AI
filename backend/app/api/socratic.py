from typing import Any, Dict, List, Optional
import chess
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.ai.coach import coach
from app.api.deps import get_current_user, get_db
from app.chess.detectors import analyze_position_signals
from app.chess.engine import ChessEngine
from app.models.chess_models import Game, GameMove, Mistake
from app.models.player_models import PlayerProfile
from app.models.socratic_models import SocraticSession, SocraticTurn
from app.models.user import User

router = APIRouter()
chess_engine = ChessEngine()


class CreateSessionRequest(BaseModel):
    game_id: Optional[str] = None
    ply: Optional[int] = None
    mistake_id: Optional[str] = None
    fen: Optional[str] = None
    auto_pick_weakness: bool = False


class CandidateMoveRequest(BaseModel):
    uci: str


class ChatMessageRequest(BaseModel):
    message: Optional[str] = None
    request_hint: bool = False


def _serialize_session(session: SocraticSession) -> Dict[str, Any]:
    return {
        "id": session.id,
        "game_id": session.game_id,
        "mistake_id": session.mistake_id,
        "fen": session.fen,
        "played_san": session.played_san,
        "best_move_san": session.best_move_san if session.status != "active" or session.hint_level >= 2 else None,
        "motifs": session.motifs_json or [],
        "board_annotations": session.annotations_json or {"arrows": [], "highlights": []},
        "hint_level": session.hint_level,
        "status": session.status,
        "shadow_replay_unlocked": session.shadow_replay_unlocked,
        "turns": [
            {
                "id": t.id,
                "role": t.role,
                "message": t.message,
                "candidate_move_uci": t.candidate_move_uci,
                "candidate_move_san": t.candidate_move_san,
                "refutation_pv": t.refutation_pv,
                "board_annotations": t.board_annotations,
                "provider": t.provider,
                "created_at": t.created_at,
            }
            for t in session.turns
        ],
    }


def _dna_summary(db: Session, user_id: str) -> Dict[str, Any]:
    profile = db.query(PlayerProfile).filter(PlayerProfile.user_id == user_id).first()
    if not profile:
        return {"weakest_axis": "tactical_vision", "behavioral_triggers": []}
    axes = {
        "tactical_vision": profile.tactical_vision_score or 50.0,
        "opening_repertoire": profile.opening_repertoire_score or 50.0,
        "middlegame_strategy": profile.middlegame_strategy_score or 50.0,
        "endgame_conversion": profile.endgame_conversion_score or 50.0,
        "king_safety": profile.king_safety_score or 50.0,
        "time_management": profile.time_management_score or 50.0,
    }
    return {
        "weakest_axis": min(axes, key=axes.get),
        "axes": axes,
        "tilt_index": profile.tilt_index,
        "behavioral_triggers": (profile.behavioral_clusters_json or {}).get("triggers", []),
    }


@router.post("/sessions")
async def create_socratic_session(
    payload: CreateSessionRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    fen: Optional[str] = payload.fen
    played_san: Optional[str] = None
    best_uci: Optional[str] = None
    best_san: Optional[str] = None
    motifs: List[str] = []
    annotations: Dict[str, Any] = {"arrows": [], "highlights": []}
    game_id = payload.game_id
    mistake_id = payload.mistake_id

    move_obj: Optional[GameMove] = None
    if mistake_id:
        mistake = db.query(Mistake).filter(Mistake.id == mistake_id).first()
        if mistake and mistake.move:
            move_obj = mistake.move
    elif game_id and payload.ply:
        move_obj = (
            db.query(GameMove)
            .filter(GameMove.game_id == game_id, GameMove.ply == payload.ply)
            .first()
        )
    elif payload.auto_pick_weakness:
        recent_mistake = (
            db.query(Mistake)
            .join(GameMove, Mistake.move_id == GameMove.id)
            .join(Game, GameMove.game_id == Game.id)
            .filter(Game.owner_id == current_user.id, Mistake.type.in_(["blunder", "mistake"]))
            .order_by(Mistake.win_prob_loss.desc())
            .first()
        )
        if recent_mistake and recent_mistake.move:
            move_obj = recent_mistake.move

    if move_obj:
        fen = move_obj.fen_before
        played_san = move_obj.san
        game_id = move_obj.game_id
        if move_obj.mistake:
            mistake_id = move_obj.mistake.id
            best_uci = move_obj.mistake.best_move
            best_san = move_obj.mistake.best_move_san
            motifs = move_obj.mistake.tactical_motifs or []
            annotations = move_obj.mistake.board_annotations or annotations

    # Default tactical training position if user has no analyzed games yet
    if not fen:
        fen = "r1bqkb1r/pppp1ppp/2n2n2/4p2Q/2B1P3/8/PPPP1PPP/RNB1K1NR w KQkq - 4 4"

    board = chess.Board(fen)
    if not best_uci or not best_san:
        eval_res = chess_engine.analyze_multipv(fen, depth=14, multipv=1)
        best_uci = eval_res.get("best_move")
        best_san = eval_res.get("best_move_san")
        if not best_uci:
            raise HTTPException(status_code=400, detail="Position is already game over")
        sig = analyze_position_signals(
            fen_before=fen,
            played_uci=best_uci,
            best_uci=best_uci,
            pv_uci=eval_res.get("principal_variation"),
            ply=board.ply() + 1,
            mate_score_before=eval_res.get("mate_score"),
        )
        if not motifs:
            motifs = sig["tactical_motifs"]
        annotations = sig["board_annotations"]

    session = SocraticSession(
        user_id=current_user.id,
        game_id=game_id,
        mistake_id=mistake_id,
        fen=fen,
        played_san=played_san,
        best_move_uci=best_uci,
        best_move_san=best_san,
        motifs_json=motifs,
        annotations_json=annotations,
        hint_level=0,
        status="active",
    )
    db.add(session)
    db.flush()

    opening = await coach.socratic_opening(
        fen=fen,
        played_san=played_san,
        best_san=best_san,
        best_uci=best_uci,
        motifs=motifs,
        hint_level=0,
    )
    first_turn = SocraticTurn(
        session_id=session.id,
        role="coach",
        message=opening["message"],
        board_annotations=annotations,
        provider=opening.get("provider", "deterministic"),
    )
    db.add(first_turn)
    db.commit()
    db.refresh(session)
    return _serialize_session(session)


@router.get("/sessions/{session_id}")
def get_socratic_session(
    session_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    session = (
        db.query(SocraticSession)
        .filter(SocraticSession.id == session_id, SocraticSession.user_id == current_user.id)
        .first()
    )
    if not session:
        raise HTTPException(status_code=404, detail="Coaching session not found")
    return _serialize_session(session)


@router.post("/sessions/{session_id}/move")
async def test_candidate_move(
    session_id: str,
    payload: CandidateMoveRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    session = (
        db.query(SocraticSession)
        .filter(SocraticSession.id == session_id, SocraticSession.user_id == current_user.id)
        .first()
    )
    if not session:
        raise HTTPException(status_code=404, detail="Coaching session not found")

    try:
        candidate_eval = chess_engine.evaluate_candidate_move(session.fen, payload.uci, depth=13)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    student_turn = SocraticTurn(
        session_id=session.id,
        role="student",
        message=f"Tested move {candidate_eval['candidate_san']}",
        candidate_move_uci=candidate_eval["candidate_uci"],
        candidate_move_san=candidate_eval["candidate_san"],
    )
    db.add(student_turn)

    feedback = await coach.socratic_candidate_feedback(
        fen=session.fen,
        candidate_eval=candidate_eval,
        best_san=session.best_move_san,
        best_uci=session.best_move_uci,
        motifs=session.motifs_json or [],
    )

    ref_arrows: List[Dict[str, str]] = []
    if not feedback["solved"] and candidate_eval.get("refutation_pv_uci"):
        ref_uci = candidate_eval["refutation_pv_uci"][0]
        ref_arrows.append({"from": ref_uci[:2], "to": ref_uci[2:4], "color": "rgba(239, 68, 68, 0.85)"})
    elif feedback["solved"]:
        ref_arrows.append(
            {
                "from": candidate_eval["candidate_uci"][:2],
                "to": candidate_eval["candidate_uci"][2:4],
                "color": "rgba(16, 185, 129, 0.9)",
            }
        )
        session.status = "solved"
        session.shadow_replay_unlocked = True

    annotations = {
        "arrows": ref_arrows or (session.annotations_json or {}).get("arrows", []),
        "highlights": (session.annotations_json or {}).get("highlights", []),
    }

    coach_turn = SocraticTurn(
        session_id=session.id,
        role="coach",
        message=feedback["message"],
        refutation_pv=candidate_eval.get("refutation_pv_san", []),
        board_annotations=annotations,
        provider=feedback.get("provider", "deterministic"),
    )
    db.add(coach_turn)
    db.commit()
    db.refresh(session)

    return {
        "session": _serialize_session(session),
        "evaluation": candidate_eval,
    }


@router.post("/sessions/{session_id}/chat")
async def chat_in_session(
    session_id: str,
    payload: ChatMessageRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    session = (
        db.query(SocraticSession)
        .filter(SocraticSession.id == session_id, SocraticSession.user_id == current_user.id)
        .first()
    )
    if not session:
        raise HTTPException(status_code=404, detail="Coaching session not found")

    if payload.request_hint:
        session.hint_level = min(2, (session.hint_level or 0) + 1)
        if session.hint_level >= 2:
            session.status = "revealed"
            session.shadow_replay_unlocked = True

        hint_resp = await coach.socratic_opening(
            fen=session.fen,
            played_san=session.played_san,
            best_san=session.best_move_san,
            best_uci=session.best_move_uci,
            motifs=session.motifs_json or [],
            hint_level=session.hint_level,
        )
        arrows = (session.annotations_json or {}).get("arrows", [])
        if session.hint_level >= 2:
            arrows = [
                {
                    "from": session.best_move_uci[:2],
                    "to": session.best_move_uci[2:4],
                    "color": "rgba(16, 185, 129, 0.9)",
                }
            ]
        turn = SocraticTurn(
            session_id=session.id,
            role="coach",
            message=hint_resp["message"],
            board_annotations={"arrows": arrows, "highlights": (session.annotations_json or {}).get("highlights", [])},
            provider=hint_resp.get("provider", "deterministic"),
        )
        db.add(turn)
        db.commit()
        db.refresh(session)
        return {"session": _serialize_session(session)}

    question = (payload.message or "").strip()
    if not question:
        raise HTTPException(status_code=400, detail="Message is required")

    db.add(SocraticTurn(session_id=session.id, role="student", message=question))
    dna = _dna_summary(db, current_user.id)
    reply = await coach.socratic_chat(
        fen=session.fen,
        question=question,
        best_san=session.best_move_san,
        best_uci=session.best_move_uci,
        motifs=session.motifs_json or [],
        dna_summary=dna,
        hint_level=session.hint_level or 0,
    )
    db.add(
        SocraticTurn(
            session_id=session.id,
            role="coach",
            message=reply["message"],
            board_annotations=session.annotations_json,
            provider=reply.get("provider", "deterministic"),
        )
    )
    db.commit()
    db.refresh(session)
    return {"session": _serialize_session(session)}
