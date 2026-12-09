from sqlalchemy import Column, String, Integer, DateTime, Boolean, ForeignKey
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
import uuid
from app.core.database import Base

class Tournament(Base):
    __tablename__ = "tournaments"

    id = Column(String, primary_key=True, index=True, default=lambda: str(uuid.uuid4()))
    name = Column(String, nullable=False)
    status = Column(String, default="upcoming") # upcoming, active, completed
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
class TournamentPlayer(Base):
    __tablename__ = "tournament_players"

    id = Column(String, primary_key=True, index=True, default=lambda: str(uuid.uuid4()))
    tournament_id = Column(String, ForeignKey("tournaments.id"))
    user_id = Column(String, ForeignKey("User.id"))
    score = Column(Integer, default=0)
    
    tournament = relationship("Tournament")
    user = relationship("User")
