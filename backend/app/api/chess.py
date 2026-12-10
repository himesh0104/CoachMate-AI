import asyncio
import json
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, BackgroundTasks, Body, Depends, HTTPException, Query
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.ai.coach import coach
from app.api.deps import get_current_user, get_db
from app.chess.analyzer import analyze_game_background, progress_bus
from app.chess.engine import ChessEngine
from app.integrations.chesscom import chesscom_client
from app.integrations.lichess import lichess_client
from app.models.chess_models import Game, GameAnalysis, GameMove
from app.models.user import User

router = APIRouter()
chess_engine = ChessEngine()


class FenRequest(BaseModel):
    fen: str
    depth: int = 15


class MoveRequest(BaseModel):
    fen: str
    move: str


class PgnRequest(BaseModel):
    pgn: str


class GameImportRequest(BaseModel):
    pgn: str
    source: str = "uploaded_pgn"


class ExternalSyncRequest(BaseModel):
    username: Optional[str] = None
    max_games: int = 5


@router.get("/{game_id}/advice/{ply}")
async def get_move_advice(
    game_id: str,
    ply: int,
    db: Session = Depends(get_db),
):
    move = db.query(GameMove).filter(GameMove.game_id == game_id, GameMove.ply == ply).first()
    if not move or not move.mistake:
        raise HTTPException(status_code=400, detail="No mistake found at this ply to give advice on.")

    advice = await coach.get_advice_for_mistake(
        fen=move.fen_before,
        mistake_san=move.san,
        best_san=move.mistake.best_move_san or move.mistake.best_move or "unknown",
        mistake_type=move.mistake.type,
        color=move.color,
        motifs=move.mistake.tactical_motifs or [],
    )
    return advice


@router.get("/recent")
def get_recent_games(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    games = (
        db.query(Game)
        .filter(Game.owner_id == current_user.id)
        .order_by(Game.created_at.desc())
        .limit(15)
        .all()
    )
    return [
        {
            "id": g.id,
            "white": g.white_player,
            "black": g.black_player,
            "result": g.result,
            "opening": g.opening_name,
            "accuracy": g.accuracy,
            "source": g.source,
            "status": g.analysis.status if g.analysis else "pending",
            "date": g.created_at,
        }
        for g in games
    ]


@router.post("/analyze")
def analyze_position(request: FenRequest):
    try:
        return chess_engine.analyze_multipv(request.fen, depth=request.depth, multipv=3)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))


@router.post("/validate")
def validate_move(request: MoveRequest):
    return {"is_legal": chess_engine.validate_move(request.fen, request.move)}


@router.post("/parse_pgn")
def parse_pgn(request: PgnRequest):
    try:
        games = chess_engine.parse_pgn(request.pgn)
        return {"games_count": len(games), "games": games}
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.post("/import_game")
def import_game(
    request: GameImportRequest,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    clean_pgn = (request.pgn or "").strip()
    if not clean_pgn:
        raise HTTPException(status_code=400, detail="PGN cannot be empty")

    try:
        games = chess_engine.parse_pgn(clean_pgn)
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Invalid PGN format: {exc}")

    if not games:
        raise HTTPException(status_code=400, detail="No valid chess moves found in PGN")

    try:
        parsed_game = games[0]
        headers = parsed_game["headers"]

        db_game = Game(
            owner_id=current_user.id,
            source=request.source,
            pgn=clean_pgn,
            white_player=headers.get("White"),
            black_player=headers.get("Black"),
            result=headers.get("Result"),
            opening_code=headers.get("ECO"),
            opening_name=headers.get("Opening") or headers.get("ECO"),
            time_control=headers.get("TimeControl"),
        )
        db.add(db_game)
        db.commit()
        db.refresh(db_game)

        analysis = GameAnalysis(game_id=db_game.id, status="pending", progress=0)
        db.add(analysis)
        db.commit()

        background_tasks.add_task(analyze_game_background, None, db_game.id)
        return {"message": "Game imported and analysis started", "game_id": db_game.id}
    except Exception as exc:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"Failed to save game: {exc}")


class PlayAiMoveRequest(BaseModel):
    fen: str
    skill_level: int = 10


@router.post("/play-ai-move")
def play_ai_move(
    payload: PlayAiMoveRequest,
    current_user: User = Depends(get_current_user),
):
    """Return Stockfish's reply move for solo sparring in /play."""
    try:
        depth = max(2, min(16, 2 + (payload.skill_level // 2)))
        res = chess_engine.analyze_multipv(payload.fen, depth=depth, multipv=1)
        return {
            "best_move": res.get("best_move"),
            "best_move_san": res.get("best_move_san"),
            "evaluation_cp": res.get("evaluation_cp"),
            "mate_score": res.get("mate_score"),
        }
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Engine move failed: {exc}")


@router.delete("/{game_id}")
def delete_game(
    game_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    game = db.query(Game).filter(Game.id == game_id, Game.owner_id == current_user.id).first()
    if not game:
        raise HTTPException(status_code=404, detail="Game not found")
    db.delete(game)
    db.commit()
    return {"message": "Game deleted"}


@router.get("/{game_id}/stream")
async def stream_game_analysis(
    game_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    game = db.query(Game).filter(Game.id == game_id, Game.owner_id == current_user.id).first()
    if not game:
        raise HTTPException(status_code=404, detail="Game not found")

    async def event_generator():
        analysis = db.query(GameAnalysis).filter(GameAnalysis.game_id == game_id).first()
        if analysis and analysis.status in ("completed", "failed"):
            yield f"data: {json.dumps({'status': analysis.status, 'progress': analysis.progress})}\n\n"
            return

        q = progress_bus.subscribe(game_id)
        try:
            yield f"data: {json.dumps({'status': analysis.status if analysis else 'pending', 'progress': analysis.progress if analysis else 0})}\n\n"
            while True:
                try:
                    event = await asyncio.wait_for(q.get(), timeout=15.0)
                    yield f"data: {json.dumps(event)}\n\n"
                    if event.get("status") in ("completed", "failed"):
                        break
                except asyncio.TimeoutError:
                    yield ": keep-alive\n\n"
        finally:
            progress_bus.unsubscribe(game_id, q)

    return StreamingResponse(event_generator(), media_type="text/event-stream")


@router.get("/{game_id}")
def get_game(
    game_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    game = db.query(Game).filter(Game.id == game_id, Game.owner_id == current_user.id).first()
    if not game:
        raise HTTPException(status_code=404, detail="Game not found")

    analysis = db.query(GameAnalysis).filter(GameAnalysis.game_id == game_id).first()

    moves: List[Dict[str, Any]] = []
    for move in sorted(game.moves, key=lambda m: m.ply):
        moves.append(
            {
                "id": move.id,
                "ply": move.ply,
                "move_number": move.move_number,
                "color": move.color,
                "san": move.san,
                "uci": move.uci,
                "fen_before": move.fen_before,
                "fen_after": move.fen_after,
                "clock_time": move.clock_time,
                "time_spent_sec": move.time_spent_sec,
                "is_time_pressure": move.is_time_pressure,
                "phase": move.phase,
                "evaluation": move.evaluation,
                "mate_score": move.mate_score,
                "win_prob_before": move.win_prob_before,
                "win_prob_after": move.win_prob_after,
                "win_prob_loss": move.win_prob_loss,
                "quality": move.quality,
                "multipv": move.multipv_json,
                "mistake": {
                    "id": move.mistake.id,
                    "type": move.mistake.type,
                    "loss": move.mistake.evaluation_loss,
                    "win_prob_loss": move.mistake.win_prob_loss,
                    "best_move": move.mistake.best_move,
                    "best_move_san": move.mistake.best_move_san,
                    "classification": move.mistake.classification,
                    "sub_classification": move.mistake.sub_classification,
                    "tactical_motifs": move.mistake.tactical_motifs or [],
                    "positional_flags": move.mistake.positional_flags or [],
                    "board_annotations": move.mistake.board_annotations or {"arrows": [], "highlights": []},
                }
                if move.mistake
                else None,
            }
        )

    return {
        "id": game.id,
        "white_player": game.white_player,
        "black_player": game.black_player,
        "result": game.result,
        "opening": game.opening_name,
        "opening_code": game.opening_code,
        "time_control": game.time_control,
        "source": game.source,
        "pgn": game.pgn,
        "moves": moves,
        "analysis": {
            "status": analysis.status if analysis else "none",
            "progress": analysis.progress if analysis else 0,
            "white_accuracy": analysis.white_accuracy if analysis else 0.0,
            "black_accuracy": analysis.black_accuracy if analysis else 0.0,
            "white_mistakes": analysis.white_mistakes if analysis else 0,
            "white_blunders": analysis.white_blunders if analysis else 0,
            "white_inaccuracies": analysis.white_inaccuracies if analysis else 0,
            "white_acpl": analysis.white_acpl if analysis else 0,
            "black_mistakes": analysis.black_mistakes if analysis else 0,
            "black_blunders": analysis.black_blunders if analysis else 0,
            "black_inaccuracies": analysis.black_inaccuracies if analysis else 0,
            "black_acpl": analysis.black_acpl if analysis else 0,
        }
        if analysis
        else None,
    }


@router.post("/import_lichess")
async def import_lichess_games(
    background_tasks: BackgroundTasks,
    username: Optional[str] = Query(None),
    max_games: int = Query(3),
    payload: Optional[ExternalSyncRequest] = Body(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    target_user = (payload.username if payload and payload.username else username) or ""
    limit = payload.max_games if payload else max_games
    if not target_user.strip():
        raise HTTPException(status_code=400, detail="Lichess username is required")

    try:
        games_data = await lichess_client.fetch_recent_games(target_user, max_games=limit)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    imported_ids: List[str] = []
    existing_ids: List[str] = []
    for gdata in games_data:
        pgn = gdata.get("pgn", "")
        if not pgn:
            continue
        ext_id = f"lichess:{gdata.get('id')}" if gdata.get("id") else None
        if ext_id:
            exists = db.query(Game).filter(Game.owner_id == current_user.id, Game.external_game_id == ext_id).first()
            if exists:
                existing_ids.append(exists.id)
                continue

        white = gdata.get("players", {}).get("white", {}).get("user", {}).get("name", "White")
        black = gdata.get("players", {}).get("black", {}).get("user", {}).get("name", "Black")
        result = "*"
        if "winner" in gdata:
            result = "1-0" if gdata["winner"] == "white" else "0-1"
        elif gdata.get("status") == "draw":
            result = "1/2-1/2"

        opening = gdata.get("opening") or {}
        game = Game(
            owner_id=current_user.id,
            source="lichess",
            external_game_id=ext_id,
            white_player=white,
            black_player=black,
            result=result,
            opening_code=opening.get("eco"),
            opening_name=opening.get("name"),
            pgn=pgn,
        )
        db.add(game)
        db.commit()
        db.refresh(game)

        db.add(GameAnalysis(game_id=game.id, status="pending", progress=0))
        db.commit()
        background_tasks.add_task(analyze_game_background, None, game.id)
        imported_ids.append(game.id)

    return {
        "message": (
            f"Imported {len(imported_ids)} new Lichess game(s) and queued Stockfish analysis."
            if imported_ids
            else f"Found {len(existing_ids)} recent Lichess game(s) already in your library."
        ),
        "imported": len(imported_ids),
        "game_ids": imported_ids,
        "existing_game_ids": existing_ids,
    }


@router.post("/import_chesscom")
async def import_chesscom_games(
    background_tasks: BackgroundTasks,
    payload: ExternalSyncRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if not payload.username or not payload.username.strip():
        raise HTTPException(status_code=400, detail="Chess.com username is required")

    try:
        games_data = await chesscom_client.fetch_recent_games(payload.username, max_games=payload.max_games)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    imported_ids: List[str] = []
    existing_ids: List[str] = []
    for gdata in games_data:
        pgn = gdata.get("pgn", "")
        if not pgn:
            continue
        ext_id = f"chesscom:{gdata.get('uuid') or gdata.get('url')}"
        exists = db.query(Game).filter(Game.owner_id == current_user.id, Game.external_game_id == ext_id).first()
        if exists:
            existing_ids.append(exists.id)
            continue

        parsed = chess_engine.parse_pgn(pgn)
        headers = parsed[0]["headers"] if parsed else {}

        game = Game(
            owner_id=current_user.id,
            source="chesscom",
            external_game_id=ext_id,
            white_player=gdata.get("white", {}).get("username") or headers.get("White"),
            black_player=gdata.get("black", {}).get("username") or headers.get("Black"),
            white_rating=gdata.get("white", {}).get("rating"),
            black_rating=gdata.get("black", {}).get("rating"),
            result=headers.get("Result"),
            opening_code=headers.get("ECO"),
            opening_name=headers.get("ECOUrl", "").split("/")[-1].replace("-", " ") if headers.get("ECOUrl") else headers.get("ECO"),
            time_control=str(gdata.get("time_control") or headers.get("TimeControl") or ""),
            pgn=pgn,
        )
        db.add(game)
        db.commit()
        db.refresh(game)

        db.add(GameAnalysis(game_id=game.id, status="pending", progress=0))
        db.commit()
        background_tasks.add_task(analyze_game_background, None, game.id)
        imported_ids.append(game.id)

    return {
        "message": (
            f"Imported {len(imported_ids)} new Chess.com game(s) and queued Stockfish analysis."
            if imported_ids
            else f"Found {len(existing_ids)} recent Chess.com game(s) already in your library."
        ),
        "imported": len(imported_ids),
        "game_ids": imported_ids,
        "existing_game_ids": existing_ids,
    }
