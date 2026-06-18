import os
from fastapi import APIRouter, HTTPException, Depends
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import User, Lesson
from app.middleware.auth import require_auth
from app.config import UPLOAD_DIR, PROJECT_ROOT

router = APIRouter(tags=["files"])


@router.get("/uploads/{filename}")
def secure_upload(filename: str, db: Session = Depends(get_db), user: User = Depends(require_auth)):
    """Protected file access — requires authentication."""
    file_path = os.path.join(UPLOAD_DIR, filename)
    if not os.path.isfile(file_path):
        legacy = os.path.join(PROJECT_ROOT, "uploads", filename)
        if os.path.isfile(legacy):
            file_path = legacy
        else:
            raise HTTPException(status_code=404, detail="Файл не найден")

    if user.role == "student":
        owned = (
            db.query(Lesson)
            .filter(
                (Lesson.student_id == user.id)
                & (
                    (Lesson.homework_task == rel)
                    | (Lesson.homework_student_reply.contains(filename))
                )
            )
            .first()
        )
        if not owned:
            raise HTTPException(status_code=403, detail="Нет доступа к файлу")
    return FileResponse(file_path)
