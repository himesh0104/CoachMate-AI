from sqlalchemy import Column, String, Integer, Float, ForeignKey, DateTime, JSON, Boolean, Text
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
import uuid
from app.core.database import Base

class CoachStudent(Base):
    __tablename__ = "coach_student"

    id = Column(String, primary_key=True, index=True, default=lambda: str(uuid.uuid4()))
    coach_id = Column(String, ForeignKey("User.id"), index=True, nullable=False)
    student_id = Column(String, ForeignKey("User.id"), index=True, nullable=False)
    status = Column(String, default="active") # active, pending, inactive
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    coach = relationship("User", foreign_keys=[coach_id])
    student = relationship("User", foreign_keys=[student_id])

class Homework(Base):
    __tablename__ = "homework"

    id = Column(String, primary_key=True, index=True, default=lambda: str(uuid.uuid4()))
    coach_id = Column(String, ForeignKey("User.id"), index=True, nullable=False)
    student_id = Column(String, ForeignKey("User.id"), index=True, nullable=False)
    item_type = Column(String, nullable=False) # 'lesson', 'puzzle', 'game'
    item_id = Column(String, nullable=False) # ID of the lesson, puzzle, etc
    status = Column(String, default="assigned") # assigned, completed
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    coach = relationship("User", foreign_keys=[coach_id])
    student = relationship("User", foreign_keys=[student_id])
