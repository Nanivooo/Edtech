from sqlalchemy import Column, Integer, String, ForeignKey, DateTime, Float
from sqlalchemy.orm import relationship
from datetime import datetime

from app.database import Base


class TopicScore(Base):
    __tablename__ = "topic_scores"

    id = Column(Integer, primary_key=True, index=True)
    student_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    topic = Column(String, nullable=False, index=True)
    task_number = Column(Integer, nullable=True)
    score_percent = Column(Float, default=0.0)
    lesson_id = Column(Integer, ForeignKey("lessons.id"), nullable=True)
    recorded_at = Column(DateTime, default=datetime.utcnow)

    student = relationship("User", back_populates="topic_scores")
