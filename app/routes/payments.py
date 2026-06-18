from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import User, Payment
from app.middleware.auth import require_admin, require_auth
from app.schemas import PaymentCreate, PaymentUpdate
from app.services import payment_service

router = APIRouter(prefix="/api", tags=["payments"])


@router.get("/students/{student_id}/payments")
def get_payments(student_id: int, db: Session = Depends(get_db), user: User = Depends(require_auth)):
    if user.role == "student" and user.id != student_id:
        raise HTTPException(status_code=403, detail="Нет доступа")
    payments = payment_service.get_student_payments(db, student_id)
    return [
        {
            "id": p.id,
            "lesson_id": p.lesson_id,
            "amount": p.amount,
            "status": p.status,
            "payment_date": p.payment_date.isoformat() if p.payment_date else None,
            "created_at": p.created_at.isoformat() if p.created_at else None,
        }
        for p in payments
    ]


@router.post("/payments")
def create_payment(data: PaymentCreate, db: Session = Depends(get_db), _: User = Depends(require_admin)):
    payment = payment_service.create_payment(
        db,
        student_id=data.student_id,
        lesson_id=data.lesson_id,
        amount=data.amount,
        status=data.status,
    )
    return {"message": "Платёж создан", "id": payment.id}


@router.patch("/payments/{payment_id}")
def update_payment(payment_id: int, data: PaymentUpdate, db: Session = Depends(get_db), _: User = Depends(require_admin)):
    payment = payment_service.update_payment_status(db, payment_id, data.status)
    return {"message": "Статус обновлён", "status": payment.status}
