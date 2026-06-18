from typing import Optional, List
from datetime import datetime
from sqlalchemy.orm import Session
from fastapi import HTTPException

from app.models import Payment, Lesson


def create_payment(
    db: Session,
    *,
    student_id: int,
    lesson_id: Optional[int],
    amount: float,
    status: str = "pending",
    payment_date: Optional[datetime] = None,
) -> Payment:
    payment = Payment(
        student_id=student_id,
        lesson_id=lesson_id,
        amount=amount,
        status=status,
        payment_date=payment_date,
    )
    db.add(payment)
    db.commit()
    db.refresh(payment)
    return payment


def update_payment_status(db: Session, payment_id: int, status: str) -> Payment:
    payment = db.query(Payment).filter(Payment.id == payment_id).first()
    if not payment:
        raise HTTPException(status_code=404, detail="Платёж не найден")
    payment.status = status
    if status == "paid":
        payment.payment_date = datetime.utcnow()
        if payment.lesson_id:
            lesson = db.query(Lesson).filter(Lesson.id == payment.lesson_id).first()
            if lesson:
                lesson.is_paid = True
    elif status == "debt" and payment.lesson_id:
        lesson = db.query(Lesson).filter(Lesson.id == payment.lesson_id).first()
        if lesson:
            lesson.is_paid = False
    db.commit()
    db.refresh(payment)
    return payment


def toggle_lesson_payment(db: Session, lesson_id: int) -> Lesson:
    lesson = db.query(Lesson).filter(Lesson.id == lesson_id).first()
    if not lesson:
        raise HTTPException(status_code=404, detail="Урок не найден")
    lesson.is_paid = not lesson.is_paid
    payment = (
        db.query(Payment)
        .filter(Payment.lesson_id == lesson_id)
        .first()
    )
    if payment:
        payment.status = "paid" if lesson.is_paid else "debt"
        payment.payment_date = datetime.utcnow() if lesson.is_paid else None
        payment.amount = lesson.cost or payment.amount
    else:
        payment = Payment(
            student_id=lesson.student_id,
            lesson_id=lesson.id,
            amount=lesson.cost or 0.0,
            status="paid" if lesson.is_paid else "debt",
            payment_date=datetime.utcnow() if lesson.is_paid else None,
        )
        db.add(payment)
    db.commit()
    db.refresh(lesson)
    return lesson


def get_student_payments(db: Session, student_id: int) -> List[Payment]:
    return (
        db.query(Payment)
        .filter(Payment.student_id == student_id)
        .order_by(Payment.created_at.desc())
        .all()
    )
