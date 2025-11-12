# app/models/auth/user.py

from sqlalchemy import Column, Integer, String, Boolean, DateTime, Enum
from sqlalchemy.orm import relationship
from datetime import datetime
from app.db.base import Base
import enum

class UserRole(str, enum.Enum):
    STUDENT = "student"
    TEACHER = "teacher"
    ADMIN = "admin"

class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String, unique=True, index=True, nullable=False)
    username = Column(String, unique=True, index=True, nullable=False)
    hashed_password = Column(String, nullable=False)
    is_active = Column(Boolean, default=True)
    is_verified = Column(Boolean, default=False)
    role = Column(Enum(UserRole), default=UserRole.STUDENT)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    notes = relationship("Note", back_populates="owner")
    quizzes = relationship("Quiz", back_populates="owner")
    flashcards = relationship("FlashcardDeck", back_populates="owner")
    alarms = relationship("Alarm", back_populates="user")
    reminders = relationship("Reminder", back_populates="user")
    files = relationship("File", back_populates="owner")
    chat_messages = relationship("ChatMessage", back_populates="sender")
    notifications = relationship("Notification", back_populates="user")