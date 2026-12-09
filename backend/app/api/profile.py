from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.analytics.profiler import recompute_player_dna
from app.api.deps import get_current_user, get_db
from app.models.chess_models import Game, GameAnalysis
from app.models.player_models import PlayerProfile, Repertoire
from app.models.user import User

router = APIRouter()


@router.get("")
def get_profile(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    profile = db.query(PlayerProfile).filter(PlayerProfile.user_id == current_user.id).first()
    if not profile:
        profile = recompute_player_dna(db, current_user.id)

    repertoires = (
        db.query(Repertoire)
        .filter(Repertoire.user_id == current_user.id)
        .order_by(Repertoire.games_played.desc())
        .limit(8)
        .all()
    )

    recent_games = (
        db.query(Game)
        .filter(Game.owner_id == current_user.id)
        .order_by(Game.created_at.desc())
        .limit(8)
        .all()
    )

    dna_axes = {
        "tactical_vision": round(profile.tactical_vision_score or 50.0, 1),
        "opening_repertoire": round(profile.opening_repertoire_score or 50.0, 1),
        "middlegame_strategy": round(profile.middlegame_strategy_score or 50.0, 1),
        "endgame_conversion": round(profile.endgame_conversion_score or 50.0, 1),
        "king_safety": round(profile.king_safety_score or 50.0, 1),
        "time_management": round(profile.time_management_score or 50.0, 1),
    }
    weakest_axis = min(dna_axes, key=dna_axes.get)

    clusters_data = profile.behavioral_clusters_json or {}

    return {
        "user_id": current_user.id,
        "username": current_user.username,
        "display_name": current_user.display_name or current_user.username,
        "total_games_analyzed": profile.total_games_analyzed or 0,
        "average_accuracy": round(profile.average_accuracy or 0.0, 1),
        "average_acpl": round(profile.average_acpl or 0.0, 1),
        "rating_estimate": profile.rating_estimate or 1200,
        # Legacy fields preserved
        "tactics_weakness": round(profile.tactics_weakness or 0.0, 1),
        "endgame_weakness": round(profile.endgame_weakness or 0.0, 1),
        "opening_weakness": round(profile.opening_weakness or 0.0, 1),
        "time_management_weakness": round(profile.time_management_weakness or 0.0, 1),
        # 6-Axis Cognitive Chess DNA
        "chess_dna": dna_axes,
        "weakest_axis": weakest_axis,
        "tilt_index": round(profile.tilt_index or 1.0, 2),
        "clock_blunder_ratio": round(profile.clock_blunder_ratio or 1.0, 2),
        "behavioral_triggers": clusters_data.get("triggers", []),
        "top_motifs": clusters_data.get("top_motifs", {}),
        "clusters": clusters_data.get("clusters", []),
        "rating_history": profile.rating_history_json or [],
        "repertoires": [
            {
                "eco": r.eco_code,
                "name": r.opening_name,
                "games_played": r.games_played,
                "average_performance": r.average_performance,
                "average_eval_after_12": r.average_eval_after_12,
                "collapse_rate": r.collapse_rate,
            }
            for r in repertoires
        ],
        "recent_games": [
            {
                "id": g.id,
                "white": g.white_player,
                "black": g.black_player,
                "result": g.result,
                "opening": g.opening_name,
                "accuracy": g.accuracy,
                "source": g.source,
                "status": g.analysis.status if g.analysis else "pending",
                "created_at": g.created_at,
            }
            for g in recent_games
        ],
    }


@router.post("/recompute")
def refresh_profile(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    profile = recompute_player_dna(db, current_user.id)
    return {
        "message": "Cognitive Chess DNA recomputed",
        "total_games_analyzed": profile.total_games_analyzed,
        "rating_estimate": profile.rating_estimate,
    }
