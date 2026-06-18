import os

from fastapi import FastAPI

from app.config import UPLOAD_DIR, PROJECT_ROOT
from app.database import engine, Base
from app import models  # noqa: F401
from app.routes import api_router
from app.services.file_service import ensure_upload_dir

os.makedirs(os.path.join(PROJECT_ROOT, "database"), exist_ok=True)
ensure_upload_dir()
Base.metadata.create_all(bind=engine)

app = FastAPI(title="EdTech Platform API")
app.include_router(api_router)


@app.on_event("startup")
def run_migrations():
    try:
        from database.migrate import migrate_sqlite, migrate_payments_from_lessons
        migrate_sqlite()
        migrate_payments_from_lessons()
    except Exception as exc:
        print(f"Migration warning: {exc}")
