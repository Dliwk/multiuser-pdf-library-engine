import os

from fastapi import APIRouter, Depends, HTTPException, UploadFile
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.auth.deps import get_current_user
from app.config import settings
from app.db import get_db
from app.models import Document, User
from app.queue import task_queue
from app.schemas import DocumentOut
from app.worker.tasks import process_document

router = APIRouter(prefix="/documents")


@router.post("", response_model=list[DocumentOut], status_code=201)
def upload(
    files: list[UploadFile],
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    user_dir = os.path.join(settings.storage_dir, str(user.id))
    os.makedirs(user_dir, exist_ok=True)

    result = []
    for file in files:
        data = file.file.read()
        if not data.startswith(b"%PDF"):
            raise HTTPException(status_code=400, detail=f"{file.filename} is not a PDF")

        doc = Document(user_id=user.id, filename=file.filename or "document.pdf", size=len(data))
        db.add(doc)
        db.commit()
        db.refresh(doc)

        with open(os.path.join(user_dir, f"{doc.id}.pdf"), "wb") as f:
            f.write(data)

        task_queue.enqueue(process_document, doc.id)
        result.append(doc)

    return result


@router.get("", response_model=list[DocumentOut])
def list_documents(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    docs = db.scalars(
        select(Document).where(Document.user_id == user.id).order_by(Document.created_at.desc())
    ).all()
    return docs


@router.get("/{doc_id}", response_model=DocumentOut)
def get_document(
    doc_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    doc = db.get(Document, doc_id)
    if doc is None or doc.user_id != user.id:
        raise HTTPException(status_code=404, detail="Document not found")
    return doc
