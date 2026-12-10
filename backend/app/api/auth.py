from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session
from datetime import timedelta
from app.core.database import get_db
from app.core.security import verify_password, get_password_hash, create_access_token
from app.core.config import settings
from app.models.user import User
from app.schemas.user import UserCreate, UserResponse
from app.schemas.token import Token
from app.api.deps import get_current_user

from sqlalchemy import or_, func
import uuid
from app.schemas.user import UserCreate, UserResponse, LoginRequest

router = APIRouter()


def _find_user_by_identifier(db: Session, identifier: str):
    clean = (identifier or "").strip().lower()
    if not clean:
        return None
    return (
        db.query(User)
        .filter(
            or_(
                func.lower(User.email) == clean,
                func.lower(User.username) == clean,
                func.lower(User.display_name) == clean,
            )
        )
        .first()
    )


@router.post("/register", response_model=UserResponse)
def register_user(user_in: UserCreate, db: Session = Depends(get_db)):
    normalized_email = user_in.email.strip().lower()
    user = db.query(User).filter(func.lower(User.email) == normalized_email).first()
    if user:
        raise HTTPException(
            status_code=400,
            detail="A user with this email already exists.",
        )

    username = (user_in.username or user_in.display_name or normalized_email.split("@")[0]).strip()
    user_username = db.query(User).filter(func.lower(User.username) == username.lower()).first()
    if user_username:
        if user_in.username:
            raise HTTPException(
                status_code=400,
                detail="A user with this username already exists.",
            )
        username = f"{username}_{uuid.uuid4().hex[:5]}"

    user = User(
        id=str(uuid.uuid4()),
        email=normalized_email,
        username=username,
        password_hash=get_password_hash(user_in.password),
        display_name=(user_in.display_name or username).strip(),
        role=user_in.role or "player",
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


@router.post("/login", response_model=Token)
def login_access_token(db: Session = Depends(get_db), form_data: OAuth2PasswordRequestForm = Depends()):
    user = _find_user_by_identifier(db, form_data.username)
    if not user or not user.password_hash or not verify_password(form_data.password, user.password_hash):
        raise HTTPException(status_code=400, detail="Incorrect email/username or password")

    access_token_expires = timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    return {
        "access_token": create_access_token(
            data={"sub": str(user.id)}, expires_delta=access_token_expires
        ),
        "token_type": "bearer",
    }


@router.post("/login-json", response_model=Token)
def login_json(payload: LoginRequest, db: Session = Depends(get_db)):
    user = _find_user_by_identifier(db, payload.username)
    if not user or not user.password_hash or not verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=400, detail="Incorrect email/username or password")

    access_token_expires = timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    return {
        "access_token": create_access_token(
            data={"sub": str(user.id)}, expires_delta=access_token_expires
        ),
        "token_type": "bearer",
    }

@router.get("/me", response_model=UserResponse)
def read_user_me(current_user: User = Depends(get_current_user)):
    return current_user


@router.get("/ws-token")
def get_ws_token(current_user: User = Depends(get_current_user)):
    access_token_expires = timedelta(minutes=15)
    token = create_access_token(
        data={"sub": str(current_user.id), "role": current_user.role},
        expires_delta=access_token_expires,
    )
    return {
        "user_id": current_user.id,
        "ws_token": token,
    }
