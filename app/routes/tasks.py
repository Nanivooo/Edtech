from fastapi import APIRouter, Depends, UploadFile, File, Form
from sqlalchemy.orm import Session
from typing import Optional

from app.database import get_db
from app.models import User, TaskBank
from app.middleware.auth import require_admin
from app.schemas import TaskCreate
from app.services import task_service
from app.services.file_service import save_upload_sync

router = APIRouter(prefix="/api", tags=["tasks"])


@router.get("/tasks")
def list_tasks(db: Session = Depends(get_db), _: User = Depends(require_admin)):
    tasks = db.query(TaskBank).order_by(TaskBank.created_at.desc()).all()
    return [
        {
            "id": t.id,
            "title": t.title,
            "description": t.description,
            "subject": t.subject,
            "topic": t.topic,
            "grade_class": t.grade_class,
            "difficulty": t.difficulty,
            "file_path": t.file_path,
            "created_at": t.created_at.isoformat() if t.created_at else None,
        }
        for t in tasks
    ]


@router.post("/tasks")
def create_task(
    title: str = Form(...),
    description: Optional[str] = Form(""),
    subject: Optional[str] = Form(""),
    topic: Optional[str] = Form(""),
    grade_class: Optional[str] = Form(""),
    difficulty: Optional[str] = Form(""),
    file: Optional[UploadFile] = File(None),
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin),
):
    file_path = save_upload_sync(file, prefix="taskbank") if file and file.filename else None
    task = task_service.create_task(
        db,
        title=title,
        description=description or None,
        subject=subject or None,
        topic=topic or None,
        grade_class=grade_class or None,
        difficulty=difficulty or None,
        file_path=file_path,
        created_by_id=admin.id,
    )
    return {"message": "Задание создано", "id": task.id}


@router.post("/lessons/{lesson_id}/attach-task/{task_id}")
def attach_task(lesson_id: int, task_id: int, db: Session = Depends(get_db), _: User = Depends(require_admin)):
    lesson = task_service.attach_task_to_lesson(db, lesson_id, task_id)
    return {"message": "Задание прикреплено к уроку", "lesson_id": lesson.id}
