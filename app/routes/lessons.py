from datetime import datetime
from typing import Optional, List
import json
import os

from fastapi import APIRouter, Request, Depends, HTTPException, UploadFile, File, Form
from fastapi.responses import RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import User, Lesson
from app.middleware.auth import get_current_user, require_admin
from app.schemas import LessonCreate, LessonReschedule, HWReview, LessonMaterialCreate
from app.services import lesson_service, homework_service, payment_service
from app.services.file_service import save_upload_sync

router = APIRouter(tags=["lessons"])

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
templates = Jinja2Templates(directory=os.path.join(BASE_DIR, "templates"))


@router.get("/lessons/{lesson_id}")
def get_lesson_detail(request: Request, lesson_id: int, db: Session = Depends(get_db)):
    user = get_current_user(request, db)
    if not user:
        return RedirectResponse(url="/login", status_code=303)
    lesson = db.query(Lesson).filter(Lesson.id == lesson_id).first()
    if not lesson:
        raise HTTPException(status_code=404, detail="Урок не найден")
    if user.role == "student" and lesson.student_id != user.id:
        return RedirectResponse(url="/student", status_code=303)
    if user.role == "student" and lesson.homework_status == "reviewed" and not lesson.homework_review_seen:
        lesson.homework_review_seen = True
        db.commit()
    return templates.TemplateResponse("lesson_detail.html", {
        "request": request,
        "user": user,
        "lesson": lesson,
        "now": datetime.now(),
    })


@router.post("/api/lessons")
def create_lesson(data: LessonCreate, db: Session = Depends(get_db), _: User = Depends(require_admin)):
    dt = datetime.strptime(data.date_time, "%Y-%m-%dT%H:%M")
    lesson = lesson_service.create_lesson(
        db,
        topic=data.topic,
        date_time=dt,
        student_id=data.student_id,
        duration_minutes=data.duration_minutes,
        cost=data.cost,
        meeting_link=data.meeting_link,
    )
    return {"message": "Урок создан!", "id": lesson.id}


@router.patch("/api/lessons/{lesson_id}/reschedule")
def reschedule_lesson(lesson_id: int, data: LessonReschedule, db: Session = Depends(get_db), _: User = Depends(require_admin)):
    dt = datetime.strptime(data.date_time, "%Y-%m-%dT%H:%M")
    lesson = lesson_service.reschedule_lesson(db, lesson_id, dt)
    return {"message": "Урок перенесён", "id": lesson.id}


@router.get("/api/lessons/calendar")
def calendar_api(
    view: str = "month",
    student_id: int = None,
    year: int = None,
    month: int = None,
    day: int = None,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    if not user:
        raise HTTPException(status_code=401, detail="Требуется авторизация")
    anchor = datetime.now()
    if year and month:
        anchor = anchor.replace(year=year, month=month, day=day or 1)
    sid = student_id if user.role == "admin" else user.id
    lessons = lesson_service.get_lessons_for_view(db, student_id=sid, view=view, anchor=anchor)
    return {
        "lessons": [
            {
                "id": l.id,
                "topic": l.topic,
                "date_time": l.date_time.isoformat(),
                "duration_minutes": l.duration_minutes,
                "student_id": l.student_id,
                "student_name": l.student.full_name if l.student else None,
                "meeting_link": l.meeting_link,
                "is_paid": l.is_paid,
            }
            for l in lessons
        ]
    }


@router.post("/api/lessons/{lesson_id}/edit")
def edit_lesson(
    lesson_id: int,
    topic: str = Form(...),
    date_time: str = Form(...),
    meeting_link: Optional[str] = Form(""),
    video_link: Optional[str] = Form(""),
    duration_minutes: Optional[int] = Form(60),
    cost: Optional[float] = Form(0),
    teacher_notes: Optional[str] = Form(""),
    homework_deadline: Optional[str] = Form(""),
    homework_description: Optional[str] = Form(""),
    homework_file: Optional[UploadFile] = File(None),
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
):
    lesson = db.query(Lesson).filter(Lesson.id == lesson_id).first()
    if not lesson:
        raise HTTPException(status_code=404, detail="Урок не найден")
    lesson.topic = topic
    lesson.date_time = datetime.strptime(date_time, "%Y-%m-%dT%H:%M")
    lesson.meeting_link = meeting_link or None
    lesson.video_link = video_link or None
    lesson.duration_minutes = duration_minutes or 60
    lesson.cost = cost or 0.0
    lesson.teacher_notes = teacher_notes or None
    lesson.homework_description = homework_description or None
    if homework_deadline:
        lesson.homework_deadline = datetime.strptime(homework_deadline, "%Y-%m-%dT%H:%M")
    else:
        lesson.homework_deadline = None
    if homework_file and homework_file.filename:
        lesson.homework_task = save_upload_sync(homework_file, prefix="task")
    db.commit()
    return {"message": "Урок обновлен!"}


@router.post("/api/lessons/{lesson_id}/materials")
def add_material(
    lesson_id: int,
    data: LessonMaterialCreate,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
):
    material = lesson_service.add_lesson_material(
        db, lesson_id,
        material_type=data.material_type,
        title=data.title,
        content=data.content,
        sort_order=data.sort_order,
    )
    return {"message": "Материал добавлен", "id": material.id}


@router.post("/api/lessons/{lesson_id}/toggle-payment")
def toggle_payment(lesson_id: int, db: Session = Depends(get_db), _: User = Depends(require_admin)):
    lesson = payment_service.toggle_lesson_payment(db, lesson_id)
    return {"message": "Статус оплаты изменен", "is_paid": lesson.is_paid}


@router.post("/api/lessons/{lesson_id}/submit-hw")
def submit_hw(
    lesson_id: int,
    homework_student_text: Optional[str] = Form(""),
    reply_files: List[UploadFile] = File(None),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    if not user:
        raise HTTPException(status_code=401, detail="Требуется авторизация")
    lesson = db.query(Lesson).filter(Lesson.id == lesson_id).first()
    if not lesson:
        raise HTTPException(status_code=404, detail="Урок не найден")
    if user.role == "student" and lesson.student_id != user.id:
        raise HTTPException(status_code=403, detail="Нет доступа")
    saved_paths = []
    if reply_files and reply_files[0].filename:
        if len(reply_files) > 15:
            raise HTTPException(status_code=400, detail="Максимум 15 файлов")
        for file in reply_files:
            if file.filename:
                saved_paths.append(save_upload_sync(file, prefix="reply"))
    homework_service.submit_homework(
        db, lesson_id,
        homework_student_text=homework_student_text,
        file_paths=saved_paths,
    )
    return {"message": "ДЗ отправлено!"}


@router.post("/api/lessons/{lesson_id}/review-hw")
def review_hw(lesson_id: int, data: HWReview, db: Session = Depends(get_db), _: User = Depends(require_admin)):
    homework_service.review_homework(
        db, lesson_id,
        result=data.result,
        comment=data.comment,
        task_scores=data.task_scores,
    )
    return {"message": "ДЗ проверено!"}
