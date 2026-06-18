from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import User
from app.middleware.auth import require_admin, require_auth
from app.schemas import StudentCreate, StudentUpdate
from app.services import user_service

router = APIRouter(prefix="/api/students", tags=["students"])


@router.post("")
def api_create_student(data: StudentCreate, db: Session = Depends(get_db), _: User = Depends(require_admin)):
    start_date = None
    if data.start_date:
        start_date = datetime.strptime(data.start_date, "%Y-%m-%d")
    student = user_service.create_student(
        db,
        full_name=data.full_name,
        email=data.email,
        password=data.password,
        phone=data.phone,
        grade_class=data.grade_class,
        subject=data.subject,
        start_date=start_date,
    )
    return {"message": "Ученик создан", "id": student.id}


@router.get("/{student_id}")
def api_get_student(student_id: int, db: Session = Depends(get_db), user: User = Depends(require_auth)):
    if user.role == "student" and user.id != student_id:
        raise HTTPException(status_code=403, detail="Нет доступа")
    if user.role not in ("admin", "student"):
        raise HTTPException(status_code=403, detail="Недостаточно прав")
    student = db.query(User).filter(User.id == student_id, User.role == "student").first()
    if not student:
        raise HTTPException(status_code=404, detail="Ученик не найден")
    stats = user_service.get_student_stats(db, student)
    return {
        "id": student.id,
        "full_name": student.full_name,
        "email": student.email,
        "phone": student.phone,
        "grade_class": student.grade_class,
        "subject": student.subject,
        "start_date": student.start_date.isoformat() if student.start_date else None,
        "stats": stats,
    }


@router.put("/{student_id}")
def api_update_student(
    student_id: int,
    data: StudentUpdate,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
):
    fields = data.model_dump(exclude_unset=True)
    if "start_date" in fields and fields["start_date"]:
        fields["start_date"] = datetime.strptime(fields["start_date"], "%Y-%m-%d")
    student = user_service.update_student(db, student_id, **fields)
    return {"message": "Ученик обновлён", "id": student.id}


@router.delete("/{student_id}")
def api_delete_student(student_id: int, db: Session = Depends(get_db), _: User = Depends(require_admin)):
    user_service.delete_student(db, student_id)
    return {"message": "Ученик удален"}
