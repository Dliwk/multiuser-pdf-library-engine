import logging

from fastapi import APIRouter, Depends, Form, HTTPException, Request, UploadFile
from fastapi.responses import FileResponse, HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session

from app.auth.deps import get_current_user_web
from app.auth.security import create_access_token
from app.db import get_db
from app.models import User
from app.routes.search import QUERY
from app.schemas import SearchResult
from app.services import documents as docs
from app.services import users

router = APIRouter()
templates = Jinja2Templates(directory="app/templates")
logger = logging.getLogger(__name__)


def human_size(num: int) -> str:  # pyright: ignore[reportReturnType]
    # we always return, but pyright cannot see this
    size = float(num)
    for unit in ("B", "KB", "MB", "GB"):
        if size < 1024 or unit == "GB":
            return f"{size:.0f} {unit}" if unit == "B" else f"{size:.1f} {unit}"
        size /= 1024


templates.env.filters["filesize"] = human_size


@router.get("/", response_class=HTMLResponse)
def index():
    return RedirectResponse("/dashboard")


@router.get("/login", response_class=HTMLResponse)
def login_page(request: Request):
    return templates.TemplateResponse(request, "login.html", {"user": None})


@router.post("/login")
def login(
    request: Request,
    username: str = Form(),
    password: str = Form(),
    db: Session = Depends(get_db),
):
    user = users.authenticate(db, username, password)
    if user is None:
        return templates.TemplateResponse(
            request, "login.html", {"user": None, "error": "Invalid credentials"}
        )
    response = RedirectResponse("/dashboard", status_code=303)
    response.set_cookie("access_token", create_access_token(user.id), httponly=True)
    return response


@router.get("/register", response_class=HTMLResponse)
def register_page(request: Request):
    return templates.TemplateResponse(request, "register.html", {"user": None})


@router.post("/register")
def register(
    request: Request,
    username: str = Form(),
    password: str = Form(),
    db: Session = Depends(get_db),
):
    user = users.create_user(db, username, password)
    if user is None:
        return templates.TemplateResponse(
            request, "register.html", {"user": None, "error": "Username already taken"}
        )
    response = RedirectResponse("/dashboard", status_code=303)
    response.set_cookie("access_token", create_access_token(user.id), httponly=True)
    return response


@router.post("/logout")
def logout():
    response = RedirectResponse("/login", status_code=303)
    response.delete_cookie("access_token")
    return response


@router.get("/dashboard", response_class=HTMLResponse)
def dashboard(
    request: Request,
    skipped: str = "",
    user: User = Depends(get_current_user_web),
    db: Session = Depends(get_db),
):
    documents = docs.list_documents(db, user)
    return templates.TemplateResponse(
        request, "dashboard.html", {"user": user, "documents": documents, "skipped": skipped}
    )


@router.post("/dashboard/upload")
def upload(
    files: list[UploadFile],
    user: User = Depends(get_current_user_web),
    db: Session = Depends(get_db),
):
    skipped = []
    for file in files:
        data = file.file.read()
        if not data.startswith(b"%PDF"):
            logger.warning("user %s uploaded non-PDF file %s, skipped", user.id, file.filename)
            skipped.append(file.filename or "file")
            continue
        docs.save_document(db, user, file.filename or "document.pdf", data)

    url = "/dashboard"
    if skipped:
        url += "?skipped=" + ", ".join(skipped)
    return RedirectResponse(url, status_code=303)


@router.post("/dashboard/delete/{doc_id}")
def delete_document(
    doc_id: int,
    user: User = Depends(get_current_user_web),
    db: Session = Depends(get_db),
):
    docs.remove_document(db, user, doc_id)
    return RedirectResponse("/dashboard", status_code=303)


@router.get("/dashboard/download/{doc_id}")
def download(
    doc_id: int,
    user: User = Depends(get_current_user_web),
    db: Session = Depends(get_db),
):
    doc = docs.get_document(db, user, doc_id)
    if doc is None:
        raise HTTPException(status_code=404, detail="Document not found")
    path = docs.document_file(user, doc_id)
    if path is None:
        raise HTTPException(status_code=404, detail="File not found")
    return FileResponse(path, media_type="application/pdf", filename=doc.filename)


@router.get("/search", response_class=HTMLResponse)
def search_page(
    request: Request,
    q: str = "",
    user: User = Depends(get_current_user_web),
    db: Session = Depends(get_db),
):
    results = []
    if q.strip():
        rows = db.execute(QUERY, {"user_id": user.id, "q": q}).mappings().all()
        results = [SearchResult(**row) for row in rows]
    return templates.TemplateResponse(
        request, "search.html", {"user": user, "q": q, "results": results}
    )
