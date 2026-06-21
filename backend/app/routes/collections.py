from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.auth.deps import get_current_user
from app.db import get_db
from app.models import User
from app.schemas import CollectionCreate, CollectionDetail, CollectionOut
from app.services import collections as svc

router = APIRouter(prefix="/collections")


@router.post("", response_model=CollectionOut, status_code=201)
def create(
    data: CollectionCreate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return svc.create_collection(db, user, data.name)


@router.get("", response_model=list[CollectionOut])
def list_collections(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return svc.list_collections(db, user)


@router.get("/{coll_id}", response_model=CollectionDetail)
def get_collection(
    coll_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    coll = svc.get_collection(db, user, coll_id)
    if coll is None:
        raise HTTPException(status_code=404, detail="Collection not found")
    return coll


@router.delete("/{coll_id}", status_code=204)
def delete(
    coll_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if not svc.remove_collection(db, user, coll_id):
        raise HTTPException(status_code=404, detail="Collection not found")


@router.post("/{coll_id}/documents/{doc_id}", status_code=204)
def add_document(
    coll_id: int,
    doc_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if not svc.add_document(db, user, coll_id, doc_id):
        raise HTTPException(status_code=404, detail="Collection or document not found")


@router.delete("/{coll_id}/documents/{doc_id}", status_code=204)
def remove_document(
    coll_id: int,
    doc_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if not svc.remove_document(db, user, coll_id, doc_id):
        raise HTTPException(status_code=404, detail="Collection or document not found")
