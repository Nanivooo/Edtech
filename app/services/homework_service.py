from typing import Optional, List
import json
from sqlalchemy.orm import Session
from fastapi import HTTPException

from app.models import Lesson, TopicScore


def submit_homework(
    db: Session,
    lesson_id: int,
    *,
    homework_student_text: Optional[str],
    file_paths: list[str],
) -> Lesson:
    lesson = db.query(Lesson).filter(Lesson.id == lesson_id).first()
    if not lesson:
        raise HTTPException(status_code=404, detail="Урок не найден")
    lesson.homework_student_text = homework_student_text
    if file_paths:
        lesson.homework_student_reply = json.dumps(file_paths)
    lesson.homework_status = "submitted"
    db.commit()
    db.refresh(lesson)
    return lesson


def review_homework(
    db: Session,
    lesson_id: int,
    *,
    result: str,
    comment: str,
    task_scores: str,
) -> Lesson:
    lesson = db.query(Lesson).filter(Lesson.id == lesson_id).first()
    if not lesson:
        raise HTTPException(status_code=404, detail="Урок не найден")
    lesson.homework_result = result
    lesson.teacher_comment = comment
    lesson.homework_task_scores = task_scores
    lesson.homework_status = "reviewed"
    lesson.homework_review_seen = False
    _sync_topic_scores(db, lesson, task_scores)
    db.commit()
    db.refresh(lesson)
    return lesson


def _sync_topic_scores(db: Session, lesson: Lesson, task_scores: str) -> None:
    try:
        scores = json.loads(task_scores)
    except (json.JSONDecodeError, TypeError):
        return
    if not isinstance(scores, dict):
        return
    for key, value in scores.items():
        task_num = None
        if isinstance(key, str) and key.startswith("task_"):
            try:
                task_num = int(key.replace("task_", ""))
            except ValueError:
                pass
        db.add(
            TopicScore(
                student_id=lesson.student_id,
                lesson_id=lesson.id,
                topic=lesson.topic or "Общее",
                task_number=task_num,
                score_percent=float(value),
            )
        )
