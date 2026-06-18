from pydantic import BaseModel, EmailStr, Field
from typing import Optional
from datetime import datetime


class LoginRequest(BaseModel):
    email: str
    password: str


class StudentCreate(BaseModel):
    full_name: str
    email: EmailStr
    phone: Optional[str] = None
    password: str = Field(min_length=4)
    grade_class: Optional[str] = None
    subject: Optional[str] = None
    start_date: Optional[str] = None


class StudentUpdate(BaseModel):
    full_name: Optional[str] = None
    email: Optional[EmailStr] = None
    phone: Optional[str] = None
    password: Optional[str] = None
    grade_class: Optional[str] = None
    subject: Optional[str] = None
    start_date: Optional[str] = None


class LessonCreate(BaseModel):
    topic: str
    date_time: str
    student_id: int
    duration_minutes: int = 60
    cost: float = 0.0
    meeting_link: Optional[str] = None


class LessonReschedule(BaseModel):
    date_time: str


class HWReview(BaseModel):
    result: str
    comment: str
    task_scores: str


class MockExamCreate(BaseModel):
    title: str
    score: int
    max_score: int
    secondary_score: str
    exam_template_id: Optional[int] = None
    date: Optional[str] = None


class ExamTemplateCreate(BaseModel):
    title: str
    subject: Optional[str] = None
    max_score: int = 100


class TaskCreate(BaseModel):
    title: str
    description: Optional[str] = None
    subject: Optional[str] = None
    topic: Optional[str] = None
    grade_class: Optional[str] = None
    difficulty: Optional[str] = None


class PaymentCreate(BaseModel):
    student_id: int
    lesson_id: Optional[int] = None
    amount: float
    status: str = "pending"


class PaymentUpdate(BaseModel):
    status: str


class LessonMaterialCreate(BaseModel):
    material_type: str = "link"
    title: str
    content: str
    sort_order: int = 0
