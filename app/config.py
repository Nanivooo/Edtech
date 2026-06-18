import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(BASE_DIR)

SECRET_KEY = os.getenv("SECRET_KEY", "super-secret-edtech-key-change-in-production")
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_HOURS = 24

_default_db = "./database/edtech.db"
_legacy_db = "./edtech.db"
if os.path.exists(os.path.join(PROJECT_ROOT, _legacy_db[2:])) and not os.path.exists(
    os.path.join(PROJECT_ROOT, _default_db[2:])
):
    DATABASE_URL = os.getenv("DATABASE_URL", f"sqlite:///{_legacy_db}")
else:
    DATABASE_URL = os.getenv("DATABASE_URL", f"sqlite:///{_default_db}")

UPLOAD_DIR = os.getenv("UPLOAD_DIR", os.path.join(PROJECT_ROOT, "uploads"))
MAX_UPLOAD_SIZE_MB = int(os.getenv("MAX_UPLOAD_SIZE_MB", "10"))
ALLOWED_UPLOAD_EXTENSIONS = {".pdf", ".png", ".jpg", ".jpeg", ".webp", ".gif"}

ROLES = ("admin", "student", "teacher")
PAYMENT_STATUSES = ("paid", "pending", "debt")
HOMEWORK_STATUSES = ("not_started", "submitted", "reviewed")
