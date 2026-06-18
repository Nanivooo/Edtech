from typing import Optional
from fastapi import Request, HTTPException, Depends

from app.config import SECRET_KEY, ALGORITHM, ROLES
from app.database import get_db
from app.models import User
import jwt
from sqlalchemy.orm import Session


def get_current_user(request: Request, db: Session = Depends(get_db)) -> Optional[User]:
    token = request.cookies.get("access_token")
    if not token:
        return None
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        email = payload.get("sub")
        if not email:
            return None
        return db.query(User).filter(User.email == email).first()
    except jwt.PyJWTError:
        return None


def require_auth(user: Optional[User] = Depends(get_current_user)) -> User:
    if not user:
        raise HTTPException(status_code=401, detail="Требуется авторизация")
    return user


def require_roles(*allowed_roles: str):
    def dependency(user: User = Depends(require_auth)) -> User:
        if user.role not in allowed_roles:
            raise HTTPException(status_code=403, detail="Недостаточно прав")
        if user.role not in ROLES:
            raise HTTPException(status_code=403, detail="Неизвестная роль")
        return user

    return dependency


require_admin = require_roles("admin")
require_student = require_roles("student")
require_admin_or_student = require_roles("admin", "student")
