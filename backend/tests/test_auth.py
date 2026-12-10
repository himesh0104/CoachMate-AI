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
            json={
                "email": "Fresh.Test@Example.COM",
                "display_name": "Fresh Test User",
                "password": "password123",
            },
        )
        assert reg_res.status_code == 200
        reg_data = reg_res.json()
        assert reg_data["email"] == "fresh.test@example.com"
        assert "id" in reg_data

        # 1. Login via OAuth2 form using lowercase email
        login_res = client.post(
            "/api/auth/login",
            data={"username": "fresh.test@example.com", "password": "password123"},
        )
        assert login_res.status_code == 200
        assert "access_token" in login_res.json()

        # 2. Login via JSON using mixed-case email
        json_email = client.post(
            "/api/auth/login-json",
            json={"username": "FRESH.TEST@EXAMPLE.COM", "password": "password123"},
        )
        assert json_email.status_code == 200

        # 3. Login via JSON using display_name (case-insensitive)
        json_name = client.post(
            "/api/auth/login-json",
            json={"username": "fresh test user", "password": "password123"},
        )
        assert json_name.status_code == 200
    finally:
        app.dependency_overrides.clear()
