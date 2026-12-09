from sqlalchemy import Column, String, Integer, Float, ForeignKey, DateTime, JSON, Boolean, Text
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
import uuid
from app.core.database import Base


class Puzzle(Base):
    __tablename__ = "puzzles"

    id = Column(String, primary_key=True, index=True, default=lambda: str(uuid.uuid4()))
    fen = Column(String, nullable=False)
    moves = Column(String, nullable=False)  # space-separated UCI moves (primary PV)
    accepted_moves = Column(JSON, nullable=True)  # MultiPV-verified equivalent winning UCI moves
    rating = Column(Integer, default=1500)
    rating_deviation = Column(Integer, default=50)
    themes = Column(String, nullable=True)  # space-separated tags
    opening_tags = Column(String, nullable=True)
    source_mistake_id = Column(String, nullable=True, index=True)
    owner_user_id = Column(String, ForeignKey("User.id"), nullable=True, index=True)
    is_user_mistake = Column(Boolean, default=False)
    axis_tag = Column(String, nullable=True)  # tactical_vision | opening_repertoire | middlegame_strategy | endgame_conversion | king_safety


class PuzzleAttempt(Base):
    __tablename__ = "puzzle_attempts"

    id = Column(String, primary_key=True, index=True, default=lambda: str(uuid.uuid4()))
    user_id = Column(String, ForeignKey("User.id"), index=True, nullable=False)
    puzzle_id = Column(String, ForeignKey("puzzles.id"), index=True, nullable=False)
    success = Column(Boolean, nullable=False)
    time_taken_seconds = Column(Integer, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    # SM-2 Spaced Repetition state
    ease_factor = Column(Float, default=2.5)
    repetitions = Column(Integer, default=0)
    interval_days = Column(Integer, default=1)
    next_review_at = Column(DateTime(timezone=True), nullable=True)


class UserPuzzleStats(Base):
    __tablename__ = "user_puzzle_stats"

    id = Column(String, primary_key=True, index=True, default=lambda: str(uuid.uuid4()))
    user_id = Column(String, ForeignKey("User.id"), unique=True, index=True, nullable=False)
    puzzle_rating = Column(Integer, default=1200)
    total_attempts = Column(Integer, default=0)
    successful_attempts = Column(Integer, default=0)
    streak_days = Column(Integer, default=0)

    user = relationship("User")
