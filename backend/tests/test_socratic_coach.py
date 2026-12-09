import asyncio
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.ai.coach import _guardrail_no_spoiler
from app.api.deps import get_current_user, get_db
from app.core.database import Base
from app.main import app
from app.models.user import User


def test_no_spoiler_guardrail():
    leaked = "You should look at playing Nxf7+ immediately."
    safe = _guardrail_no_spoiler(leaked, "Nxf7+", "e5f7", hint_level=0)
    assert "Nxf7" not in safe
    revealed = _guardrail_no_spoiler(leaked, "Nxf7+", "e5f7", hint_level=2)
    assert "Nxf7+" in revealed


def test_socratic_session_endpoints():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=engine)
    TestingSession = sessionmaker(autocommit=False, autoflush=False, bind=engine)

    db = TestingSession()
    user = User(id="soc_u1", email="soc@example.com", username="soc_user")
    db.add(user)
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
        # Mate in 1 Scholar's mate setup
        fen = "r1bqkb1r/pppp1ppp/2n2n2/4p2Q/2B1P3/8/PPPP1PPP/RNB1K1NR w KQkq - 4 4"
        res = client.post("/api/coach-ai/sessions", json={"fen": fen})
        assert res.status_code == 200
        sess = res.json()
        assert sess["status"] == "active"
        assert sess["best_move_san"] is None  # Hidden before reveal/solve
        assert len(sess["turns"]) == 1

        # Test suboptimal candidate move a2a3
        wrong_res = client.post(f"/api/coach-ai/sessions/{sess['id']}/move", json={"uci": "a2a3"})
        assert wrong_res.status_code == 200
        assert wrong_res.json()["evaluation"]["is_accepted"] is False

        # Test winning move h5f7 (Qxf7#)
        win_res = client.post(f"/api/coach-ai/sessions/{sess['id']}/move", json={"uci": "h5f7"})
        assert win_res.status_code == 200
        win_data = win_res.json()
        assert win_data["evaluation"]["is_accepted"] is True
        assert win_data["session"]["status"] == "solved"
        assert win_data["session"]["shadow_replay_unlocked"] is True
    finally:
        app.dependency_overrides.clear()
