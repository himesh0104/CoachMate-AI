from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.database import Base, get_db
from app.main import app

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


def test_register_and_login_user():
    app.dependency_overrides[get_db] = override_get_db
    try:
        client = TestClient(app)
        reg_res = client.post(
            "/api/auth/register",
            json={"email": "fresh_test@example.com", "username": "fresh_testuser", "password": "password123"},
        )
        assert reg_res.status_code == 200
        reg_data = reg_res.json()
        assert reg_data["email"] == "fresh_test@example.com"
        assert "id" in reg_data

        login_res = client.post(
            "/api/auth/login",
            data={"username": "fresh_testuser", "password": "password123"},
        )
        assert login_res.status_code == 200
        login_data = login_res.json()
        assert "access_token" in login_data
        assert login_data["token_type"] == "bearer"
    finally:
        app.dependency_overrides.clear()
