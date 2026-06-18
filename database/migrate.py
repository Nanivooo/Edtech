"""Database migration script for EdTech platform.

Run: python -m database.migrate

Adds new columns and tables without dropping existing data.
"""

import sqlite3
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.config import DATABASE_URL, PROJECT_ROOT
from app.database import engine, Base
from app import models  # noqa: F401


def get_db_path() -> str:
    path = DATABASE_URL.replace("sqlite:///", "")
    if path.startswith("./"):
        full = os.path.join(PROJECT_ROOT, path[2:])
    else:
        full = path
    legacy = os.path.join(PROJECT_ROOT, "edtech.db")
    if not os.path.exists(full) and os.path.exists(legacy):
        print(f"Using legacy database at {legacy}")
        return legacy
    return full


def column_exists(cursor, table: str, column: str) -> bool:
    cursor.execute(f"PRAGMA table_info({table})")
    return any(row[1] == column for row in cursor.fetchall())


def table_exists(cursor, table: str) -> bool:
    cursor.execute(
        "SELECT name FROM sqlite_master WHERE type='table' AND name=?",
        (table,),
    )
    return cursor.fetchone() is not None


USER_COLUMNS = [
    ("phone", "VARCHAR"),
    ("grade_class", "VARCHAR"),
    ("subject", "VARCHAR"),
    ("start_date", "DATETIME"),
    ("created_at", "DATETIME"),
]

LESSON_COLUMNS = [
    ("duration_minutes", "INTEGER DEFAULT 60"),
    ("cost", "REAL DEFAULT 0.0"),
    ("attended", "BOOLEAN DEFAULT 1"),
    ("task_bank_id", "INTEGER"),
    ("teacher_notes", "TEXT"),
]

MOCK_EXAM_COLUMNS = [
    ("exam_template_id", "INTEGER"),
]


def migrate_sqlite():
    db_path = get_db_path()
    if not os.path.exists(db_path):
        print(f"Database not found at {db_path}. Creating fresh schema...")
        Base.metadata.create_all(bind=engine)
        print("Fresh database created.")
        return

    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()

    for col, col_type in USER_COLUMNS:
        if not column_exists(cursor, "users", col):
            cursor.execute(f"ALTER TABLE users ADD COLUMN {col} {col_type}")
            print(f"  + users.{col}")

    for col, col_type in LESSON_COLUMNS:
        if table_exists(cursor, "lessons") and not column_exists(cursor, "lessons", col):
            cursor.execute(f"ALTER TABLE lessons ADD COLUMN {col} {col_type}")
            print(f"  + lessons.{col}")

    for col, col_type in MOCK_EXAM_COLUMNS:
        if table_exists(cursor, "mock_exams") and not column_exists(cursor, "mock_exams", col):
            cursor.execute(f"ALTER TABLE mock_exams ADD COLUMN {col} {col_type}")
            print(f"  + mock_exams.{col}")

    conn.commit()
    conn.close()

    Base.metadata.create_all(bind=engine)
    print("New tables created (if missing): task_bank, payments, exam_templates, topic_scores, lesson_materials")


def migrate_payments_from_lessons():
    """Create Payment records from legacy lesson.is_paid flags."""
    from app.database import SessionLocal
    from app.models import Lesson, Payment

    db = SessionLocal()
    try:
        lessons = db.query(Lesson).all()
        migrated = 0
        for lesson in lessons:
            existing = (
                db.query(Payment)
                .filter(Payment.lesson_id == lesson.id)
                .first()
            )
            if existing:
                continue
            status = "paid" if lesson.is_paid else "debt"
            if lesson.date_time and lesson.date_time > __import__("datetime").datetime.utcnow():
                status = "pending"
            payment = Payment(
                student_id=lesson.student_id,
                lesson_id=lesson.id,
                amount=lesson.cost or 0.0,
                status=status,
                payment_date=lesson.date_time if lesson.is_paid else None,
            )
            db.add(payment)
            migrated += 1
        db.commit()
        if migrated:
            print(f"Migrated {migrated} payment records from lessons.")
    finally:
        db.close()


def sync_topic_scores_from_homework():
    """Parse homework_task_scores JSON and populate topic_scores."""
    import json
    from app.database import SessionLocal
    from app.models import Lesson, TopicScore

    db = SessionLocal()
    try:
        lessons = (
            db.query(Lesson)
            .filter(Lesson.homework_task_scores.isnot(None))
            .filter(Lesson.homework_status == "reviewed")
            .all()
        )
        created = 0
        for lesson in lessons:
            try:
                scores = json.loads(lesson.homework_task_scores)
            except (json.JSONDecodeError, TypeError):
                continue
            if not isinstance(scores, dict):
                continue
            for key, value in scores.items():
                task_num = None
                if key.startswith("task_"):
                    try:
                        task_num = int(key.replace("task_", ""))
                    except ValueError:
                        pass
                exists = (
                    db.query(TopicScore)
                    .filter(
                        TopicScore.student_id == lesson.student_id,
                        TopicScore.lesson_id == lesson.id,
                        TopicScore.task_number == task_num,
                    )
                    .first()
                )
                if exists:
                    continue
                db.add(
                    TopicScore(
                        student_id=lesson.student_id,
                        lesson_id=lesson.id,
                        topic=lesson.topic or "Общее",
                        task_number=task_num,
                        score_percent=float(value),
                    )
                )
                created += 1
        db.commit()
        if created:
            print(f"Synced {created} topic score records from homework reviews.")
    finally:
        db.close()


if __name__ == "__main__":
    print("=== EdTech Database Migration ===")
    migrate_sqlite()
    migrate_payments_from_lessons()
    sync_topic_scores_from_homework()
    print("Migration complete.")
