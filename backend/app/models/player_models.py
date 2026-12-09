from sqlalchemy import Column, String, Integer, Float, ForeignKey, DateTime, JSON
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
import uuid
from app.core.database import Base


class PlayerProfile(Base):
    __tablename__ = "player_profiles"

    id = Column(String, primary_key=True, index=True, default=lambda: str(uuid.uuid4()))
    user_id = Column(String, ForeignKey("User.id"), unique=True, index=True, nullable=False)

    # Aggregated stats
    total_games_analyzed = Column(Integer, default=0)
    average_accuracy = Column(Float, default=0.0)
    average_acpl = Column(Float, default=0.0)
    rating_estimate = Column(Integer, default=1200)

    # Legacy 4-axis weakness scores (0 to 100, higher means weaker; preserved for backward compatibility)
    tactics_weakness = Column(Float, default=0.0)
    endgame_weakness = Column(Float, default=0.0)
    opening_weakness = Column(Float, default=0.0)
    time_management_weakness = Column(Float, default=0.0)

    # 6-Axis Cognitive Chess DNA strength scores (0 to 100, higher means stronger)
    tactical_vision_score = Column(Float, default=50.0)
    opening_repertoire_score = Column(Float, default=50.0)
    middlegame_strategy_score = Column(Float, default=50.0)
    endgame_conversion_score = Column(Float, default=50.0)
    king_safety_score = Column(Float, default=50.0)
    time_management_score = Column(Float, default=50.0)

    # Behavioral & Tilt Analytics
    tilt_index = Column(Float, default=0.0)  # Multiplier > 1.0 indicates tilt cascade propensity
    clock_blunder_ratio = Column(Float, default=1.0)  # Blunder rate under pressure / normal rate
    behavioral_clusters_json = Column(JSON, nullable=True)  # Scikit-Learn identified triggers & blindspots
    rating_history_json = Column(JSON, nullable=True)  # Per-game chronological accuracy/rating points

    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    user = relationship("User")


class Repertoire(Base):
    __tablename__ = "repertoires"

    id = Column(String, primary_key=True, index=True, default=lambda: str(uuid.uuid4()))
    user_id = Column(String, ForeignKey("User.id"), index=True, nullable=False)
    color = Column(String, nullable=False)  # w or b
    eco_code = Column(String, nullable=False)
    opening_name = Column(String, nullable=False)
    games_played = Column(Integer, default=0)
    average_performance = Column(Float, default=0.0)
    average_eval_after_12 = Column(Float, default=0.0)
    collapse_rate = Column(Float, default=0.0)

    user = relationship("User")
