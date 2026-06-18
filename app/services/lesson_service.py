from typing import Optional, List
import calendar
from datetime import datetime, date, timedelta
from sqlalchemy.orm import Session
from fastapi import HTTPException

from app.models import Lesson, LessonMaterial, Payment, User


def get_month_nav(year: int, month: int) -> tuple:
    prev_m = month - 1 if month > 1 else 12
    prev_y = year if month > 1 else year - 1
    next_m = month + 1 if month < 12 else 1
    next_y = year if month < 12 else year + 1
    return prev_y, prev_m, next_y, next_m


def get_calendar_data(lessons: List[Lesson], year: int, month: int) -> list:
    cal = calendar.monthcalendar(year, month)
    calendar_data = []
    for week in cal:
        week_data = []
        for day in week:
            if day == 0:
                week_data.append({"day": 0, "lessons": [], "pay_status": "none", "deadlines": []})
            else:
                day_date = date(year, month, day)
                day_lessons = [l for l in lessons if l.date_time.date() == day_date]
                day_deadlines = [
                    l for l in lessons
                    if l.homework_deadline and l.homework_deadline.date() == day_date
                ]
                if not day_lessons:
                    pay_status = "no_lessons"
                else:
                    all_paid = all(l.is_paid for l in day_lessons)
                    any_paid = any(l.is_paid for l in day_lessons)
                    if all_paid:
                        pay_status = "all_paid"
                    elif any_paid:
                        pay_status = "partially_paid"
                    else:
                        pay_status = "none_paid"
                week_data.append({
                    "day": day,
                    "lessons": day_lessons,
                    "pay_status": pay_status,
                    "deadlines": day_deadlines,
                })
        calendar_data.append(week_data)
    return calendar_data


def create_lesson(
    db: Session,
    *,
    topic: str,
    date_time: datetime,
    student_id: int,
    duration_minutes: int = 60,
    cost: float = 0.0,
    meeting_link: Optional[str] = None,
) -> Lesson:
    student = db.query(User).filter(User.id == student_id, User.role == "student").first()
    if not student:
        raise HTTPException(status_code=404, detail="Ученик не найден")
    lesson = Lesson(
        topic=topic,
        date_time=date_time,
        student_id=student_id,
        duration_minutes=duration_minutes,
        cost=cost,
        meeting_link=meeting_link,
    )
    db.add(lesson)
    db.flush()
    payment = Payment(
        student_id=student_id,
        lesson_id=lesson.id,
        amount=cost,
        status="pending",
    )
    db.add(payment)
    db.commit()
    db.refresh(lesson)
    return lesson


def reschedule_lesson(db: Session, lesson_id: int, new_date_time: datetime) -> Lesson:
    lesson = db.query(Lesson).filter(Lesson.id == lesson_id).first()
    if not lesson:
        raise HTTPException(status_code=404, detail="Урок не найден")
    lesson.date_time = new_date_time
    db.commit()
    db.refresh(lesson)
    return lesson


def get_lessons_for_view(
    db: Session,
    *,
    student_id: Optional[int] = None,
    view: str = "month",
    anchor: Optional[datetime] = None,
) -> List[Lesson]:
    query = db.query(Lesson)
    if student_id:
        query = query.filter(Lesson.student_id == student_id)
    now = anchor or datetime.now()
    if view == "day":
        start = now.replace(hour=0, minute=0, second=0, microsecond=0)
        end = start + timedelta(days=1)
    elif view == "week":
        start = (now - timedelta(days=now.weekday())).replace(hour=0, minute=0, second=0, microsecond=0)
        end = start + timedelta(days=7)
    else:
        start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
        if now.month == 12:
            end = start.replace(year=now.year + 1, month=1)
        else:
            end = start.replace(month=now.month + 1)
    return (
        query.filter(Lesson.date_time >= start, Lesson.date_time < end)
        .order_by(Lesson.date_time.asc())
        .all()
    )


def add_lesson_material(
    db: Session,
    lesson_id: int,
    *,
    material_type: str,
    title: str,
    content: str,
    sort_order: int = 0,
) -> LessonMaterial:
    lesson = db.query(Lesson).filter(Lesson.id == lesson_id).first()
    if not lesson:
        raise HTTPException(status_code=404, detail="Урок не найден")
    material = LessonMaterial(
        lesson_id=lesson_id,
        material_type=material_type,
        title=title,
        content=content,
        sort_order=sort_order,
    )
    db.add(material)
    db.commit()
    db.refresh(material)
    return material
