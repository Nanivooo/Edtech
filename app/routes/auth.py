from fastapi import APIRouter, Request, Response, Depends, HTTPException
from fastapi.responses import RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas import LoginRequest
from app.services.auth_service import authenticate_user, create_access_token
from app.middleware.auth import get_current_user

router = APIRouter(tags=["auth"])

BASE_DIR = __import__("os").path.dirname(__import__("os").path.dirname(__import__("os").path.abspath(__file__)))
templates = Jinja2Templates(directory=__import__("os").path.join(BASE_DIR, "templates"))


@router.get("/")
def read_root():
    return RedirectResponse(url="/login")


@router.get("/login")
def get_login_page(request: Request):
    return templates.TemplateResponse("login.html", {"request": request})


@router.post("/api/login")
def login(data: LoginRequest, response: Response, db: Session = Depends(get_db)):
    user = authenticate_user(db, data.email, data.password)
    if not user:
        raise HTTPException(status_code=400, detail="Неверный email или пароль")
    token = create_access_token(user)
    response.set_cookie(key="access_token", value=token, httponly=True, max_age=86400)
    return {"message": "Успешный вход!", "role": user.role}


@router.get("/logout")
def logout():
    response = RedirectResponse(url="/login", status_code=303)
    response.delete_cookie("access_token")
    return response
