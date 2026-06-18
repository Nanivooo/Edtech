from typing import Optional
from datetime import datetime
from sqlalchemy.orm import Session
from fastapi import HTTPException

from app.models import MockExam, ExamTemplate


def create_exam_template(
    db: Session,
    *,
    title: str,
    subject: Optional[str] = None,
    max_score: int = 100,
) -> ExamTemplate:
    template = ExamTemplate(title=title, subject=subject, max_score=max_score)
    db.add(template)
    db.commit()
    db.refresh(template)
    return template


def add_mock_exam_result(
    db: Session,
    student_id: int,
    *,
    title: str,
    score: int,
    max_score: int,
    secondary_score: str,
    exam_template_id: Optional[int] = None,
    exam_date: Optional[datetime] = None,
) -> MockExam:
    exam = MockExam(
        title=title,
        score=score,
        max_score=max_score,
        secondary_score=secondary_score,
        student_id=student_id,
        exam_template_id=exam_template_id,
        date=exam_date or datetime.utcnow(),
    )
    db.add(exam)
    db.commit()
    db.refresh(exam)
    return exam
