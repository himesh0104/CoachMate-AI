from sqlalchemy import Column, String, Integer, Float, ForeignKey, DateTime, JSON, Boolean, Text
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
import uuid
from app.core.database import Base


class SocraticSession(Base):
    __tablename__ = "socratic_sessions"

    id = Column(String, primary_key=True, index=True, default=lambda: str(uuid.uuid4()))
    user_id = Column(String, ForeignKey("User.id"), index=True, nullable=False)
    game_id = Column(String, ForeignKey("Game.id"), nullable=True, index=True)
    mistake_id = Column(String, ForeignKey("mistakes.id"), nullable=True, index=True)
    fen = Column(String, nullable=False)
    played_san = Column(String, nullable=True)
    best_move_uci = Column(String, nullable=False)
    best_move_san = Column(String, nullable=False)
    motifs_json = Column(JSON, nullable=True)
    annotations_json = Column(JSON, nullable=True)
    hint_level = Column(Integer, default=0)
    status = Column(String, default="active")  # active, solved, revealed
    shadow_replay_unlocked = Column(Boolean, default=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    turns = relationship("SocraticTurn", back_populates="session", cascade="all, delete-orphan", order_by="SocraticTurn.created_at")


class SocraticTurn(Base):
    __tablename__ = "socratic_turns"

    id = Column(String, primary_key=True, index=True, default=lambda: str(uuid.uuid4()))
    session_id = Column(String, ForeignKey("socratic_sessions.id"), index=True, nullable=False)
    role = Column(String, nullable=False)  # coach, student, system
    message = Column(Text, nullable=False)
    candidate_move_uci = Column(String, nullable=True)
    candidate_move_san = Column(String, nullable=True)
    refutation_pv = Column(JSON, nullable=True)
    board_annotations = Column(JSON, nullable=True)
    provider = Column(String, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    session = relationship("SocraticSession", back_populates="turns")
