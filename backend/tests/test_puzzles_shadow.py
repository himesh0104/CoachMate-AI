from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.api.deps import get_current_user, get_db
from app.core.database import Base
from app.main import app
from app.models.puzzle_models import Puzzle
from app.models.user import User


def test_multipv_puzzle_and_shadow_replay():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=engine)
    TestingSession = sessionmaker(autocommit=False, autoflush=False, bind=engine)

    db = TestingSession()
    user = User(id="puz_u1", email="puz@example.com", username="puz_user")
    db.add(user)
    puzzle = Puzzle(
        id="p1",
        fen="r1bqkb1r/pppp1ppp/2n2n2/4p2Q/2B1P3/8/PPPP1PPP/RNB1K1NR w KQkq - 4 4",
        moves="h5f7",
        accepted_moves=["h5f7", "c4f7"],
        rating=1200,
        themes="mate fork",
        owner_user_id="puz_u1",
        is_user_mistake=True,
        axis_tag="tactical_vision",
    )
    db.add(puzzle)
    db.commit()

    def override_db():
        try:
            s = TestingSession()
            yield s
        finally:
            s.close()

    app.dependency_overrides[get_db] = override_db
    app.dependency_overrides[get_current_user] = lambda: user

    try:
        client = TestClient(app)

        cur_res = client.get("/api/puzzles/curriculum")
        assert cur_res.status_code == 200
        assert cur_res.json()["next_puzzle"]["id"] == "p1"

        # Alternative accepted MultiPV move c4f7 should be accepted!
        val_res = client.post("/api/puzzles/p1/validate-move", json={"uci": "c4f7", "move_index": 0})
        assert val_res.status_code == 200
        assert val_res.json()["correct"] is True

        att_res = client.post("/api/puzzles/p1/attempt?success=true&time_taken=5")
        assert att_res.status_code == 200
        assert att_res.json()["interval_days"] == 1
        assert att_res.json()["new_rating"] > 1200

        # Shadow Replay start & step
        sr_start = client.post("/api/puzzles/shadow-replay/start", json={})
        assert sr_start.status_code == 200
        fen = sr_start.json()["fen"]

        sr_step = client.post(
            "/api/puzzles/shadow-replay/step",
            json={"fen": fen, "user_uci": "h5f7", "plies_completed": 0, "max_plies": 3},
        )
        assert sr_step.status_code == 200
        assert sr_step.json()["accepted"] is True
        assert sr_step.json()["completed"] is True
    finally:
        app.dependency_overrides.clear()
