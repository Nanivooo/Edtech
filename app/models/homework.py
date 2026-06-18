from sqlalchemy import Column, Integer, String, ForeignKey, DateTime, Text
from sqlalchemy.orm import relationship
from datetime import datetime

from app.database import Base


class TaskBank(Base):
    __tablename__ = "task_bank"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String, index=True)
    description = Column(Text, nullable=True)
    subject = Column(String, nullable=True, index=True)
    topic = Column(String, nullable=True)
    grade_class = Column(String, nullable=True)
    difficulty = Column(String, nullable=True)
    file_path = Column(String, nullable=True)
    created_by_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    lessons = relationship("Lesson", back_populates="task_bank")


class Assignment(Base):
    """Legacy table kept for backward compatibility."""

    __tablename__ = "assignments"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String, index=True)
    description_or_link = Column(Text)
    difficulty = Column(String)
    created_at = Column(DateTime, default=datetime.utcnow)
