"""HTML pages plus health and /api/me."""

from pathlib import Path

from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates

from .auth import current_user
from .models import Me

router = APIRouter()
pages = Jinja2Templates(directory=Path(__file__).parent / "templates")


@router.get("/", response_class=HTMLResponse)
def home(request: Request):
    return pages.TemplateResponse(request, "index.html", {"active": "feed"})


@router.get("/upload", response_class=HTMLResponse)
def upload_page(request: Request):
    return pages.TemplateResponse(request, "upload.html", {"active": "upload"})


@router.get("/api/health")
def health() -> dict:
    return {"status": "ok"}


@router.get("/api/me", response_model=Me)
def me(request: Request) -> Me:
    user = current_user(request)
    if user is None:
        return Me(signed_in=False)
    return Me(signed_in=True, user_id=user.user_id, name=user.name)
