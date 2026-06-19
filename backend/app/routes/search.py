from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.auth.deps import get_current_user
from app.db import get_db
from app.models import User
from app.schemas import SearchResult

router = APIRouter()

QUERY = text("""
    SELECT c.document_id, d.filename, c.page_no, c.text
    FROM chunks c
    JOIN documents d ON d.id = c.document_id
    WHERE c.user_id = :user_id
      AND c.tsv @@ websearch_to_tsquery('english', :q)
    ORDER BY ts_rank(c.tsv, websearch_to_tsquery('english', :q)) DESC
    LIMIT 50
""")


@router.get("/search", response_model=list[SearchResult])
def search(
    q: str,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if not q.strip():
        return []
    rows = db.execute(QUERY, {"user_id": user.id, "q": q}).mappings().all()
    return [SearchResult(**row) for row in rows]
