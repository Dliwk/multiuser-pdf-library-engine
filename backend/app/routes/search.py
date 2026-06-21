from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.auth.deps import get_current_user
from app.db import get_db
from app.models import User
from app.schemas import SearchResult
from app.services import search as svc

router = APIRouter()


@router.get("/search", response_model=list[SearchResult])
def search(
    q: str,
    collection_id: int | None = None,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return svc.search(db, user, q, collection_id)
