from fastapi import APIRouter, Depends, HTTPException, UploadFile
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.auth.deps import get_current_user
from app.db import get_db
from app.models import User
from app.schemas import DocumentOut
from app.services import documents as svc

router = APIRouter(prefix="/documents")


@router.post("", response_model=list[DocumentOut], status_code=201)
def upload(
    files: list[UploadFile],
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    result = []
    for file in files:
        data = file.file.read()
        if not data.startswith(b"%PDF"):
            raise HTTPException(status_code=400, detail=f"{file.filename} is not a PDF")
        result.append(svc.save_document(db, user, file.filename or "document.pdf", data))
    return result


@router.get("", response_model=list[DocumentOut])
def list_documents(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return svc.list_documents(db, user)


@router.get("/{doc_id}", response_model=DocumentOut)
def get_document(
    doc_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    doc = svc.get_document(db, user, doc_id)
    if doc is None:
        raise HTTPException(status_code=404, detail="Document not found")
    return doc


@router.get("/{doc_id}/download")
def download_document(
    doc_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    doc = svc.get_document(db, user, doc_id)
    if doc is None:
        raise HTTPException(status_code=404, detail="Document not found")
    path = svc.document_file(user, doc_id)
    if path is None:
        raise HTTPException(status_code=404, detail="File not found")
    return FileResponse(path, media_type="application/pdf", filename=doc.filename)


@router.delete("/{doc_id}", status_code=204)
def delete_document(
    doc_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if not svc.remove_document(db, user, doc_id):
        raise HTTPException(status_code=404, detail="Document not found")
