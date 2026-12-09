from sqlalchemy import Column, String, Integer, Float, ForeignKey, DateTime, JSON, Boolean, Text
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
import uuid
from app.core.database import Base

class Course(Base):
    __tablename__ = "courses"

    id = Column(String, primary_key=True, index=True, default=lambda: str(uuid.uuid4()))
    title = Column(String, nullable=False)
    description = Column(Text, nullable=True)
    category = Column(String, nullable=False) # openings, endgames, tactics, strategy
    difficulty = Column(Integer, default=1) # 1 to 5
    
    lessons = relationship("Lesson", back_populates="course", cascade="all, delete-orphan", order_by="Lesson.order")

class Lesson(Base):
    __tablename__ = "lessons"

    id = Column(String, primary_key=True, index=True, default=lambda: str(uuid.uuid4()))
    course_id = Column(String, ForeignKey("courses.id"), nullable=False)
    title = Column(String, nullable=False)
    content = Column(Text, nullable=False) # Markdown content
    fen_position = Column(String, nullable=True) # Starting position for interaction
    order = Column(Integer, default=0)
    is_generative = Column(Boolean, default=False)
    
    course = relationship("Course", back_populates="lessons")
    progress = relationship("UserLessonProgress", back_populates="lesson", cascade="all, delete-orphan")

class UserLessonProgress(Base):
    __tablename__ = "user_lesson_progress"

    id = Column(String, primary_key=True, index=True, default=lambda: str(uuid.uuid4()))
    user_id = Column(String, ForeignKey("User.id"), index=True, nullable=False)
    lesson_id = Column(String, ForeignKey("lessons.id"), index=True, nullable=False)
    completed = Column(Boolean, default=False)
    completed_at = Column(DateTime(timezone=True), nullable=True)
    score = Column(Integer, nullable=True)
    
    user = relationship("User")
    lesson = relationship("Lesson", back_populates="progress")
