from fastapi import APIRouter

from app.routes import auth, admin, student, students, lessons, tasks, payments, exams, files

api_router = APIRouter()
api_router.include_router(auth.router)
api_router.include_router(admin.router)
api_router.include_router(students.router)
api_router.include_router(student.router)
api_router.include_router(lessons.router)
api_router.include_router(tasks.router)
api_router.include_router(payments.router)
api_router.include_router(exams.router)
api_router.include_router(files.router)
