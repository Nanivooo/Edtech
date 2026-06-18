from typing import Optional
from datetime import datetime
from sqlalchemy.orm import Session
from fastapi import HTTPException

from app.models import TaskBank, Lesson


def create_task(
    db: Session,
    *,
    title: str,
    description: Optional[str] = None,
    subject: Optional[str] = None,
    topic: Optional[str] = None,
    grade_class: Optional[str] = None,
    difficulty: Optional[str] = None,
    file_path: Optional[str] = None,
    created_by_id: Optional[int] = None,
) -> TaskBank:
    task = TaskBank(
        title=title,
        description=description,
        subject=subject,
        topic=topic,
        grade_class=grade_class,
        difficulty=difficulty,
        file_path=file_path,
        created_by_id=created_by_id,
    )
    db.add(task)
    db.commit()
    db.refresh(task)
    return task


def attach_task_to_lesson(db: Session, lesson_id: int, task_id: int) -> Lesson:
    lesson = db.query(Lesson).filter(Lesson.id == lesson_id).first()
    task = db.query(TaskBank).filter(TaskBank.id == task_id).first()
    if not lesson or not task:
        raise HTTPException(status_code=404, detail="Урок или задание не найдены")
    lesson.task_bank_id = task.id
    if task.file_path:
        lesson.homework_task = task.file_path
    if task.description:
        lesson.homework_description = task.description
    db.commit()
    db.refresh(lesson)
    return lesson
