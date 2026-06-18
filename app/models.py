"""Backward-compatible re-exports. Use app.models package instead."""
from app.models import (  # noqa: F401
    User,
    Lesson,
    LessonMaterial,
    TaskBank,
    Assignment,
    Payment,
    MockExam,
    ExamTemplate,
    TopicScore,
)
from app.database import Base
