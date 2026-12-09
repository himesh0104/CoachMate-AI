from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.analytics.profiler import recompute_player_dna
from app.core.database import Base
import app.models  # noqa: F401
from app.models.chess_models import Game, GameAnalysis, GameMove, Mistake
from app.models.user import User


def _memory_db():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=engine)
    return sessionmaker(autocommit=False, autoflush=False, bind=engine)()


def test_recompute_player_dna_and_tilt_clusters():
    db = _memory_db()
    user = User(id="u1", email="dna@example.com", username="dna_user")
    db.add(user)
    db.commit()

    game = Game(id="g1", owner_id="u1", source="manual", pgn="1. e4 e5 1-0", accuracy=72.5)
    db.add(game)
    db.add(
        GameAnalysis(
            game_id="g1",
            status="completed",
            progress=100,
            white_accuracy=72.5,
            black_accuracy=75.0,
            white_acpl=45,
            black_acpl=40,
        )
    )
    db.flush()

    # Create 8 moves with mistakes in time pressure & consecutive tilt cascade
    for i in range(1, 9):
        is_err = i in (3, 5, 6, 7, 8)
        mv = GameMove(
            game_id="g1",
            ply=i,
            move_number=(i + 1) // 2,
            color="w" if i % 2 else "b",
            san="Nf3" if i % 2 else "Nc6",
            uci="g1f3",
            fen_before="rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1",
            fen_after="rnbqkbnr/pppppppp/8/8/8/5N2/PPPPPPPP/RNBQKB1R b KQkq - 1 1",
            clock_time=45 if i >= 5 else 240,
            is_time_pressure=(i >= 5),
            phase="middlegame" if i <= 6 else "endgame",
            win_prob_before=55.0,
            win_prob_after=35.0 if is_err else 54.0,
            win_prob_loss=20.0 if is_err else 1.0,
            quality="blunder" if is_err else "good",
        )
        db.add(mv)
        db.flush()
        if is_err:
            db.add(
                Mistake(
                    move_id=mv.id,
                    type="blunder",
                    evaluation_before=0.5,
                    evaluation_after=-2.5,
                    evaluation_loss=3.0,
                    win_prob_loss=20.0,
                    best_move="e2e4",
                    best_move_san="e4",
                    classification="tactical",
                    sub_classification="fork",
                    tactical_motifs=["fork"],
                    positional_flags=[],
                )
            )
    db.commit()

    profile = recompute_player_dna(db, "u1")
    assert profile.total_games_analyzed == 1
    assert 10.0 <= profile.tactical_vision_score <= 99.0
    assert profile.clock_blunder_ratio >= 1.0
    clusters_json = profile.behavioral_clusters_json or {}
    assert "triggers" in clusters_json
    assert "fork" in clusters_json.get("top_motifs", {})
    assert len(clusters_json.get("triggers", [])) >= 1
