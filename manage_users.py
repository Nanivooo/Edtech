import sys
import bcrypt
from datetime import datetime

from app.database import SessionLocal, engine, Base
from app.models import User, Lesson

Base.metadata.create_all(bind=engine)


def hash_password(password: str) -> str:
    salt = bcrypt.gensalt()
    return bcrypt.hashpw(password.encode("utf-8"), salt).decode("utf-8")


def create_user(email: str, password: str, full_name: str, role: str = "student", **extra):
    db = SessionLocal()
    try:
        existing_user = db.query(User).filter(User.email == email).first()
        if existing_user:
            print(f"❌ Ошибка: Пользователь с email {email} уже существует!")
            return None

        new_user = User(
            email=email,
            hashed_password=hash_password(password),
            full_name=full_name,
            role=role,
            is_paid=True if role == "admin" else False,
            **extra,
        )
        db.add(new_user)
        db.commit()
        print(f"✅ Успех: {role.capitalize()} {full_name} ({email}) успешно добавлен в базу!")
        return new_user
    except Exception as e:
        db.rollback()
        print(f"💥 Ошибка при создании пользователя: {e}")
        return None
    finally:
        db.close()


if __name__ == "__main__":
    print("--- Инициализация базы данных ---")
    from database.migrate import migrate_sqlite, migrate_payments_from_lessons

    migrate_sqlite()
    migrate_payments_from_lessons()

    admin = create_user(
        email="admin@test.ru",
        password="adminpass",
        full_name="Главный Администратор",
        role="admin",
    )

    student = create_user(
        email="student@test.ru",
        password="12345",
        full_name="Иван Иванов",
        role="student",
        phone="+7 900 000-00-01",
        grade_class="11",
        subject="Математика",
        start_date=datetime.utcnow(),
    )

    if student:
        db = SessionLocal()
        try:
            existing_lesson = db.query(Lesson).first()
            if not existing_lesson:
                today_lesson_date = datetime.now().replace(hour=18, minute=30, second=0, microsecond=0)
                test_lesson = Lesson(
                    topic="Тригонометрия: Формулы приведения в задании №12",
                    date_time=today_lesson_date,
                    meeting_link="https://zoom.us/j/test_meeting_id",
                    duration_minutes=60,
                    cost=1500.0,
                    is_paid=False,
                    homework_status="not_started",
                    student_id=student.id,
                )
                db.add(test_lesson)
                db.commit()
                print("📅 Успех: Создан стартовый урок для Ивана!")
        except Exception as e:
            db.rollback()
            print(f"💥 Не удалось создать стартовый урок: {e}")
        finally:
            db.close()
