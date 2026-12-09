from sqlalchemy import Column, String, Integer, DateTime
from sqlalchemy.sql import func
import uuid
from app.core.database import Base

class User(Base):
    __tablename__ = "User"

    id = Column(String, primary_key=True, index=True, default=lambda: str(uuid.uuid4()))
    email = Column(String, unique=True, index=True, nullable=False)
    username = Column("name", String, unique=True, index=True, nullable=True)
    password_hash = Column("passwordHash", String, nullable=True)
    display_name = Column(String, nullable=True)
    avatar = Column("image", String, nullable=True)
    role = Column(String, default="player", nullable=False)
    tier = Column(String, default="free", nullable=False)
    created_at = Column("createdAt", DateTime(timezone=True), server_default=func.now())
    updated_at = Column("updatedAt", DateTime(timezone=True), server_default=func.now(), default=func.now(), onupdate=func.now())
    last_login = Column(DateTime(timezone=True), nullable=True)
