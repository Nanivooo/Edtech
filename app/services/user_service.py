from typing import Optional
from datetime import datetime
from sqlalchemy.orm import Session
from fastapi import HTTPException

from app.models import User, Lesson, Payment, MockExam
from app.services.auth_service import hash_password


def create_student(
    db: Session,
    *,
    full_name: str,
    email: str,
    password: str,
    phone: Optional[str] = None,
    grade_class: Optional[str] = None,
    subject: Optional[str] = None,
    start_date: Optional[datetime] = None,
) -> User:
    existing = db.query(User).filter(User.email == email).first()
    if existing:
        raise HTTPException(status_code=400, detail="Пользователь с таким email уже существует")
    student = User(
        full_name=full_name,
        email=email,
        phone=phone,
        hashed_password=hash_password(password),
        role="student",
        grade_class=grade_class,
        subject=subject,
        start_date=start_date or datetime.utcnow(),
    )
    db.add(student)
    db.commit()
    db.refresh(student)
    return student


def update_student(db: Session, student_id: int, **fields) -> User:
    student = db.query(User).filter(User.id == student_id, User.role == "student").first()
    if not student:
        raise HTTPException(status_code=404, detail="Ученик не найден")
    if "password" in fields and fields["password"]:
        student.hashed_password = hash_password(fields.pop("password"))
    if "email" in fields and fields["email"] != student.email:
        dup = db.query(User).filter(User.email == fields["email"]).first()
        if dup:
            raise HTTPException(status_code=400, detail="Email уже занят")
    for key, value in fields.items():
        if hasattr(student, key) and value is not None:
            setattr(student, key, value)
    db.commit()
    db.refresh(student)
    return student


def delete_student(db: Session, student_id: int) -> None:
    student = db.query(User).filter(User.id == student_id).first()
    if not student:
        raise HTTPException(status_code=404, detail="Ученик не найден")
    db.delete(student)
    db.commit()


def get_student_stats(db: Session, student: User) -> dict:
    lessons = db.query(Lesson).filter(Lesson.student_id == student.id).all()
    total = len(lessons)
    attended = sum(1 for l in lessons if l.attended)
    hw_debts = [
        l for l in lessons
        if l.homework_status == "not_started" and (l.homework_task or l.homework_description)
    ]
    reviewed = [l for l in lessons if l.homework_status == "reviewed" and l.homework_result]
    avg_result = None
    if reviewed:
        scores = []
        for l in reviewed:
            try:
                scores.append(float(l.homework_result.replace(",", ".")))
            except (ValueError, AttributeError):
                pass
        if scores:
            avg_result = round(sum(scores) / len(scores), 1)
    payments_debt = (
        db.query(Payment)
        .filter(Payment.student_id == student.id, Payment.status == "debt")
        .count()
    )
    return {
        "total_lessons": total,
        "attended": attended,
        "hw_debts": len(hw_debts),
        "payment_debts": payments_debt,
        "avg_result": avg_result,
    }
