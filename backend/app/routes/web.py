import logging

from fastapi import APIRouter, Depends, Form, HTTPException, Request, UploadFile
from fastapi.responses import FileResponse, HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session

from app.auth.deps import get_current_user_web
from app.auth.security import create_access_token
from app.db import get_db
from app.models import User
from app.services import collections as colls
from app.services import documents as docs
from app.services import search as search_svc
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


PAGE_SIZE = 20


@router.get("/dashboard", response_class=HTMLResponse)
def dashboard(
    request: Request,
    page: int = 1,
    skipped: str = "",
    user: User = Depends(get_current_user_web),
    db: Session = Depends(get_db),
):
    page = max(page, 1)
    total = docs.count_documents(db, user)
    pages = max((total + PAGE_SIZE - 1) // PAGE_SIZE, 1)
    documents = docs.list_documents(db, user, limit=PAGE_SIZE, offset=(page - 1) * PAGE_SIZE)
    collections = colls.list_collections(db, user)
    return templates.TemplateResponse(
        request,
        "dashboard.html",
        {
            "user": user,
            "documents": documents,
            "skipped": skipped,
            "collections": collections,
            "page": page,
            "pages": pages,
        },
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
    collection_id: str | None = None,
    user: User = Depends(get_current_user_web),
    db: Session = Depends(get_db),
):
    cid = int(collection_id) if collection_id else None
    results = search_svc.search(db, user, q, cid)
    collections = colls.list_collections(db, user)
    collection_name = next((c.name for c in collections if c.id == cid), None)
    return templates.TemplateResponse(
        request,
        "search.html",
        {
            "user": user,
            "q": q,
            "results": results,
            "collections": collections,
            "collection_id": collection_id,
            "collection_name": collection_name,
        },
    )


@router.post("/dashboard/add-to-collection/{doc_id}")
def add_to_collection(
    doc_id: int,
    collection_id: int = Form(),
    user: User = Depends(get_current_user_web),
    db: Session = Depends(get_db),
):
    colls.add_document(db, user, collection_id, doc_id)
    return RedirectResponse("/dashboard", status_code=303)


@router.get("/collections", response_class=HTMLResponse)
def collections_page(
    request: Request,
    user: User = Depends(get_current_user_web),
    db: Session = Depends(get_db),
):
    collections = colls.list_collections(db, user)
    return templates.TemplateResponse(
        request, "collections.html", {"user": user, "collections": collections}
    )


@router.post("/collections")
def create_collection(
    name: str = Form(),
    user: User = Depends(get_current_user_web),
    db: Session = Depends(get_db),
):
    colls.create_collection(db, user, name)
    return RedirectResponse("/collections", status_code=303)


@router.post("/collections/{coll_id}/delete")
def delete_collection(
    coll_id: int,
    user: User = Depends(get_current_user_web),
    db: Session = Depends(get_db),
):
    colls.remove_collection(db, user, coll_id)
    return RedirectResponse("/collections", status_code=303)


@router.get("/collections/{coll_id}", response_class=HTMLResponse)
def collection_detail(
    request: Request,
    coll_id: int,
    user: User = Depends(get_current_user_web),
    db: Session = Depends(get_db),
):
    coll = colls.get_collection(db, user, coll_id)
    if coll is None:
        raise HTTPException(status_code=404, detail="Collection not found")
    return templates.TemplateResponse(
        request,
        "collection_detail.html",
        {"user": user, "collection": coll},
    )


@router.post("/collections/{coll_id}/remove/{doc_id}")
def collection_remove(
    coll_id: int,
    doc_id: int,
    user: User = Depends(get_current_user_web),
    db: Session = Depends(get_db),
):
    colls.remove_document(db, user, coll_id, doc_id)
    return RedirectResponse(f"/collections/{coll_id}", status_code=303)
