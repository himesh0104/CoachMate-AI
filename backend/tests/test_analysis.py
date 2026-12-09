from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

import app.chess.analyzer as analyzer_mod
from app.api.deps import get_current_user, get_db
from app.core.database import Base
from app.main import app
from app.models.user import User

engine = create_engine(
    "sqlite://",
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base.metadata.create_all(bind=engine)


def override_get_db():
    try:
        db = TestingSessionLocal()
        yield db
    finally:
        db.close()


def override_get_current_user():
    db = TestingSessionLocal()
    u = db.query(User).filter(User.id == "testuser123").first()
    if not u:
        u = User(id="testuser123", username="testuser", email="test@example.com")
        db.add(u)
        db.commit()
        db.refresh(u)
    db.close()
    return u


def test_import_game(monkeypatch):
    monkeypatch.setattr(analyzer_mod, "SessionLocal", TestingSessionLocal)
    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[get_current_user] = override_get_current_user
    try:
        client = TestClient(app)
        pgn = """[Event "FIDE World Cup 2017"]
[Site "Tbilisi GEO"]
[Date "2017.09.09"]
[Round "4.1"]
[White "Carlsen, M."]
[Black "Bu Xiangzhi"]
[Result "0-1"]
[WhiteElo "2827"]
[BlackElo "2710"]
[EventDate "2017.09.03"]
[ECO "C55"]

1. e4 e5 2. Nf3 Nc6 3. Bc4 Nf6 0-1
"""
        response = client.post("/api/chess/import_game", json={"pgn": pgn})
        assert response.status_code == 200
        data = response.json()
        assert "game_id" in data

        game_id = data["game_id"]
        res = client.get(f"/api/chess/{game_id}")
        assert res.status_code == 200
        g = res.json()
        assert g["white_player"] == "Carlsen, M."
        assert g["analysis"]["status"] in ["processing", "completed", "pending", "failed"]
    finally:
        app.dependency_overrides.clear()
