import os
import uuid
import shutil
from fastapi import UploadFile, HTTPException

from app.config import UPLOAD_DIR, MAX_UPLOAD_SIZE_MB, ALLOWED_UPLOAD_EXTENSIONS


def ensure_upload_dir():
    os.makedirs(UPLOAD_DIR, exist_ok=True)


def validate_file(file: UploadFile) -> None:
    if not file or not file.filename:
        return
    ext = os.path.splitext(file.filename)[1].lower()
    if ext not in ALLOWED_UPLOAD_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail=f"Недопустимый формат файла. Разрешены: {', '.join(sorted(ALLOWED_UPLOAD_EXTENSIONS))}",
        )


async def save_upload(file: UploadFile, prefix: str = "file") -> str:
    validate_file(file)
    content = await file.read()
    max_bytes = MAX_UPLOAD_SIZE_MB * 1024 * 1024
    if len(content) > max_bytes:
        raise HTTPException(
            status_code=400,
            detail=f"Файл слишком большой. Максимум {MAX_UPLOAD_SIZE_MB} МБ",
        )
    ensure_upload_dir()
    ext = os.path.splitext(file.filename)[1].lower() or ".bin"
    unique_name = f"{prefix}_{uuid.uuid4().hex}{ext}"
    file_path = os.path.join(UPLOAD_DIR, unique_name)
    with open(file_path, "wb") as buffer:
        buffer.write(content)
    return f"/uploads/{unique_name}"


def save_upload_sync(file: UploadFile, prefix: str = "file") -> str:
    validate_file(file)
    ensure_upload_dir()
    ext = os.path.splitext(file.filename)[1].lower() or ".bin"
    unique_name = f"{prefix}_{uuid.uuid4().hex}{ext}"
    file_path = os.path.join(UPLOAD_DIR, unique_name)
    with open(file_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)
    return f"/uploads/{unique_name}"
