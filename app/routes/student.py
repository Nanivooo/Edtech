from datetime import datetime
from fastapi import APIRouter, Request, Depends
from fastapi.responses import RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session
import os

from app.database import get_db
from app.models import Lesson
from app.middleware.auth import get_current_user
from app.services import lesson_service, payment_service

router = APIRouter(prefix="/student", tags=["student"])

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
templates = Jinja2Templates(directory=os.path.join(BASE_DIR, "templates"))

MONTH_NAMES = [
    "Январь", "Февраль", "Март", "Апрель", "Май", "Июнь",
    "Июль", "Август", "Сентябрь", "Октябрь", "Ноябрь", "Декабрь",
]


def _student_context(request, user, db, year=None, month=None):
    now = datetime.now()
    y = year or now.year
    m = month or now.month
    prev_y, prev_m, next_y, next_m = lesson_service.get_month_nav(y, m)
    student_lessons = db.query(Lesson).filter(Lesson.student_id == user.id).all()
    cal_data = lesson_service.get_calendar_data(student_lessons, y, m)
    return {
        "request": request,
        "user": user,
        "calendar": cal_data,
        "month_name": MONTH_NAMES[m - 1],
        "year": y,
        "prev_y": prev_y,
        "prev_m": prev_m,
        "next_y": next_y,
        "next_m": next_m,
        "now": now,
    }


def _require_student(request, db):
    user = get_current_user(request, db)
    if not user or user.role != "student":
        return None
    return user


@router.get("")
def get_student_dashboard(request: Request, year: int = None, month: int = None, db: Session = Depends(get_db)):
    user = _require_student(request, db)
    if not user:
        return RedirectResponse(url="/login", status_code=303)

    now = datetime.now()
    ctx = _student_context(request, user, db, year, month)
    student_lessons = db.query(Lesson).filter(Lesson.student_id == user.id).all()
    upcoming_lesson = (
        db.query(Lesson)
        .filter(Lesson.student_id == user.id, Lesson.date_time >= now)
        .order_by(Lesson.date_time.asc())
        .first()
    )
    past_lessons = (
        db.query(Lesson)
        .filter(Lesson.student_id == user.id, Lesson.date_time < now)
        .order_by(Lesson.date_time.desc())
        .all()
    )
    hw_debts = [
        l for l in student_lessons
        if l.homework_status == "not_started" and (l.homework_task or l.homework_description)
    ]
    unpaid_past_lessons = [l for l in student_lessons if l.date_time < now and not l.is_paid]
    reviewed_hws = (
        db.query(Lesson)
        .filter(
            Lesson.student_id == user.id,
            Lesson.homework_status == "reviewed",
            Lesson.homework_review_seen == False,
        )
        .order_by(Lesson.date_time.desc())
        .all()
    )
    payments = payment_service.get_student_payments(db, user.id)
    pending_payments = [p for p in payments if p.status in ("pending", "debt")]

    ctx.update({
        "upcoming_lesson": upcoming_lesson,
        "past_lessons": past_lessons,
        "hw_debts": hw_debts,
        "unpaid_past_lessons": unpaid_past_lessons,
        "reviewed_hws": reviewed_hws,
        "payments": payments[:5],
        "pending_payments": pending_payments,
    })
    return templates.TemplateResponse("student_dashboard.html", ctx)


@router.get("/schedule")
def student_schedule(request: Request, year: int = None, month: int = None, db: Session = Depends(get_db)):
    user = _require_student(request, db)
    if not user:
        return RedirectResponse(url="/login", status_code=303)
    ctx = _student_context(request, user, db, year, month)
    ctx["lessons"] = (
        db.query(Lesson)
        .filter(Lesson.student_id == user.id)
        .order_by(Lesson.date_time.asc())
        .all()
    )
    return templates.TemplateResponse("student_schedule.html", ctx)


@router.get("/homework")
def student_homework(request: Request, db: Session = Depends(get_db)):
    user = _require_student(request, db)
    if not user:
        return RedirectResponse(url="/login", status_code=303)
    lessons = (
        db.query(Lesson)
        .filter(Lesson.student_id == user.id)
        .filter((Lesson.homework_task.isnot(None)) | (Lesson.homework_description.isnot(None)))
        .order_by(Lesson.homework_deadline.desc().nulls_last())
        .all()
    )
    return templates.TemplateResponse("student_homework.html", {
        "request": request,
        "user": user,
        "lessons": lessons,
        "now": datetime.now(),
    })


@router.get("/results")
def student_results(request: Request, db: Session = Depends(get_db)):
    user = _require_student(request, db)
    if not user:
        return RedirectResponse(url="/login", status_code=303)
    reviewed = (
        db.query(Lesson)
        .filter(Lesson.student_id == user.id, Lesson.homework_status == "reviewed")
        .order_by(Lesson.date_time.desc())
        .all()
    )
    return templates.TemplateResponse("student_results.html", {
        "request": request,
        "user": user,
        "lessons": reviewed,
    })


@router.get("/payments")
def student_payments_page(request: Request, db: Session = Depends(get_db)):
    user = _require_student(request, db)
    if not user:
        return RedirectResponse(url="/login", status_code=303)
    payments = payment_service.get_student_payments(db, user.id)
    return templates.TemplateResponse("student_payments.html", {
        "request": request,
        "user": user,
        "payments": payments,
    })
