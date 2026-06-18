from datetime import datetime
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import User, ExamTemplate
from app.middleware.auth import require_admin, require_auth
from app.schemas import MockExamCreate, ExamTemplateCreate
from app.services import exam_service, analytics_service

router = APIRouter(prefix="/api", tags=["exams", "analytics"])


@router.post("/students/{student_id}/mock-exams")
def add_mock_exam(student_id: int, data: MockExamCreate, db: Session = Depends(get_db), _: User = Depends(require_admin)):
    exam_date = datetime.strptime(data.date, "%Y-%m-%d") if data.date else None
    exam = exam_service.add_mock_exam_result(
        db, student_id,
        title=data.title,
        score=data.score,
        max_score=data.max_score,
        secondary_score=data.secondary_score,
        exam_template_id=data.exam_template_id,
        exam_date=exam_date,
    )
    return {"message": "Результат пробника успешно добавлен!", "id": exam.id}


@router.get("/exam-templates")
def list_exam_templates(db: Session = Depends(get_db), _: User = Depends(require_admin)):
    templates = db.query(ExamTemplate).order_by(ExamTemplate.created_at.desc()).all()
    return [
        {"id": t.id, "title": t.title, "subject": t.subject, "max_score": t.max_score}
        for t in templates
    ]


@router.post("/exam-templates")
def create_exam_template(data: ExamTemplateCreate, db: Session = Depends(get_db), _: User = Depends(require_admin)):
    template = exam_service.create_exam_template(
        db, title=data.title, subject=data.subject, max_score=data.max_score,
    )
    return {"message": "Шаблон пробника создан", "id": template.id}


@router.get("/students/{student_id}/analytics")
def student_analytics(student_id: int, db: Session = Depends(get_db), user: User = Depends(require_auth)):
    if user.role == "student" and user.id != student_id:
        from fastapi import HTTPException
        raise HTTPException(status_code=403, detail="Нет доступа")
    return analytics_service.get_student_analytics(db, student_id)
