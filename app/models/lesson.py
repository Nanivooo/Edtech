from sqlalchemy import Column, Integer, String, Boolean, ForeignKey, DateTime, Text, Float
from sqlalchemy.orm import relationship
from datetime import datetime

from app.database import Base


class Lesson(Base):
    __tablename__ = "lessons"

    id = Column(Integer, primary_key=True, index=True)
    topic = Column(String, index=True)
    date_time = Column(DateTime, default=datetime.utcnow, index=True)
    duration_minutes = Column(Integer, default=60)
    cost = Column(Float, default=0.0)
    attended = Column(Boolean, default=True)

    meeting_link = Column(String, nullable=True)
    video_link = Column(String, nullable=True)
    is_paid = Column(Boolean, default=False)

    homework_deadline = Column(DateTime, nullable=True)
    homework_description = Column(Text, nullable=True)
    homework_task = Column(Text, nullable=True)
    task_bank_id = Column(Integer, ForeignKey("task_bank.id"), nullable=True)

    homework_student_text = Column(Text, nullable=True)
    homework_student_reply = Column(Text, nullable=True)
    homework_status = Column(String, default="not_started")
    homework_result = Column(String, nullable=True)
    homework_task_scores = Column(Text, nullable=True)
    teacher_comment = Column(Text, nullable=True)
    teacher_notes = Column(Text, nullable=True)
    homework_review_seen = Column(Boolean, default=False)

    student_id = Column(Integer, ForeignKey("users.id"))
    student = relationship("User", back_populates="lessons")
    task_bank = relationship("TaskBank", back_populates="lessons")
    materials = relationship("LessonMaterial", back_populates="lesson", cascade="all, delete-orphan")
    payments = relationship("Payment", back_populates="lesson", cascade="all, delete-orphan")


class LessonMaterial(Base):
    __tablename__ = "lesson_materials"

    id = Column(Integer, primary_key=True, index=True)
    lesson_id = Column(Integer, ForeignKey("lessons.id"), nullable=False)
    material_type = Column(String, default="file")
    title = Column(String, nullable=False)
    content = Column(Text, nullable=False)
    sort_order = Column(Integer, default=0)
    created_at = Column(DateTime, default=datetime.utcnow)

    lesson = relationship("Lesson", back_populates="materials")
