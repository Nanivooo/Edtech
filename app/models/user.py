from sqlalchemy import Column, Integer, String, Boolean, DateTime
from sqlalchemy.orm import relationship
from datetime import datetime

from app.database import Base


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    full_name = Column(String, index=True)
    email = Column(String, unique=True, index=True)
    phone = Column(String, nullable=True)
    hashed_password = Column(String)
    is_paid = Column(Boolean, default=False)
    role = Column(String, default="student", index=True)
    grade_class = Column(String, nullable=True)
    subject = Column(String, nullable=True)
    start_date = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    lessons = relationship("Lesson", back_populates="student", cascade="all, delete-orphan")
    mock_exams = relationship("MockExam", back_populates="student", cascade="all, delete-orphan")
    payments = relationship("Payment", back_populates="student", cascade="all, delete-orphan")
    topic_scores = relationship("TopicScore", back_populates="student", cascade="all, delete-orphan")
