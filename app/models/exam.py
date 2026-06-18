from sqlalchemy import Column, Integer, String, ForeignKey, DateTime
from sqlalchemy.orm import relationship
from datetime import datetime

from app.database import Base


class ExamTemplate(Base):
    __tablename__ = "exam_templates"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String, nullable=False)
    subject = Column(String, nullable=True)
    max_score = Column(Integer, default=100)
    created_at = Column(DateTime, default=datetime.utcnow)

    results = relationship("MockExam", back_populates="exam_template")


class MockExam(Base):
    __tablename__ = "mock_exams"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String, default="Пробник")
    date = Column(DateTime, default=datetime.utcnow)
    score = Column(Integer, default=0)
    max_score = Column(Integer, default=31)
    secondary_score = Column(String, nullable=True)
    exam_template_id = Column(Integer, ForeignKey("exam_templates.id"), nullable=True)

    student_id = Column(Integer, ForeignKey("users.id"))
    student = relationship("User", back_populates="mock_exams")
    exam_template = relationship("ExamTemplate", back_populates="results")
