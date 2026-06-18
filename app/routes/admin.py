from datetime import datetime
from fastapi import APIRouter, Request, Depends, HTTPException, UploadFile, File, Form
from fastapi.responses import RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session
from typing import Optional
import os
import json

from app.database import get_db
from app.models import User, Lesson, TaskBank
from app.middleware.auth import get_current_user, require_admin
from app.services import user_service, lesson_service

router = APIRouter(prefix="/admin", tags=["admin"])

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
templates = Jinja2Templates(directory=os.path.join(BASE_DIR, "templates"))

MONTH_NAMES = [
    "Январь", "Февраль", "Март", "Апрель", "Май", "Июнь",
    "Июль", "Август", "Сентябрь", "Октябрь", "Ноябрь", "Декабрь",
]


@router.get("")
def get_admin_dashboard(
    request: Request,
    year: int = None,
    month: int = None,
    db: Session = Depends(get_db),
):
    user = get_current_user(request, db)
    if not user or user.role != "admin":
        return RedirectResponse(url="/login", status_code=303)

    now = datetime.now()
    y = year or now.year
    m = month or now.month
    prev_y, prev_m, next_y, next_m = lesson_service.get_month_nav(y, m)

    students = db.query(User).filter(User.role == "student").all()
    all_lessons = db.query(Lesson).all()
    today_lessons = [l for l in all_lessons if l.date_time.date() == now.date()]
    unreviewed_hws = [l for l in all_lessons if l.homework_status == "submitted"]
    cal_data = lesson_service.get_calendar_data(all_lessons, y, m)

    return templates.TemplateResponse("admin_dashboard.html", {
        "request": request,
        "user": user,
        "users": students,
        "calendar": cal_data,
        "today_lessons": today_lessons,
        "unreviewed_hws": unreviewed_hws,
        "month_name": MONTH_NAMES[m - 1],
        "year": y,
        "prev_y": prev_y,
        "prev_m": prev_m,
        "next_y": next_y,
        "next_m": next_m,
    })


@router.get("/students/{student_id}")
def get_student_profile(
    request: Request,
    student_id: int,
    year: int = None,
    month: int = None,
    db: Session = Depends(get_db),
):
    user = get_current_user(request, db)
    if not user or user.role != "admin":
        return RedirectResponse(url="/login", status_code=303)

    student = db.query(User).filter(User.id == student_id).first()
    if not student:
        raise HTTPException(status_code=404, detail="Ученик не найден")

    now = datetime.now()
    y = year or now.year
    m = month or now.month
    prev_y, prev_m, next_y, next_m = lesson_service.get_month_nav(y, m)

    student_lessons = db.query(Lesson).filter(Lesson.student_id == student.id).all()
    hw_debts = [
        l for l in student_lessons
        if l.homework_status == "not_started" and (l.homework_task or l.homework_description)
    ]
    stats = user_service.get_student_stats(db, student)
    cal_data = lesson_service.get_calendar_data(student_lessons, y, m)
    homework_list = [
        l for l in student_lessons
        if l.homework_task or l.homework_description
    ]

    return templates.TemplateResponse("student_profile.html", {
        "request": request,
        "user": user,
        "student": student,
        "hw_debts": hw_debts,
        "stats": stats,
        "homework_list": homework_list,
        "calendar": cal_data,
        "month_name": MONTH_NAMES[m - 1],
        "year": y,
        "prev_y": prev_y,
        "prev_m": prev_m,
        "next_y": next_y,
        "next_m": next_m,
    })


@router.get("/tasks")
def get_task_bank_page(request: Request, db: Session = Depends(get_db)):
    user = get_current_user(request, db)
    if not user or user.role != "admin":
        return RedirectResponse(url="/login", status_code=303)
    tasks = db.query(TaskBank).order_by(TaskBank.created_at.desc()).all()
    return templates.TemplateResponse("admin_tasks.html", {
        "request": request,
        "user": user,
        "tasks": tasks,
    })

