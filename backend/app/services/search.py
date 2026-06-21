from sqlalchemy import text
from sqlalchemy.orm import Session

from app.models import User
from app.schemas import SearchResult

_BASE = """
    SELECT c.document_id, d.filename, c.page_no,
        ts_headline('english', c.text, websearch_to_tsquery('english', :q),
            'MaxFragments=2, MaxWords=35, MinWords=15') AS text
    FROM chunks c
    JOIN documents d ON d.id = c.document_id
    {join}
    WHERE c.user_id = :user_id
      AND c.tsv @@ websearch_to_tsquery('english', :q)
      {filter}
    ORDER BY ts_rank(c.tsv, websearch_to_tsquery('english', :q)) DESC
    LIMIT 50
"""

_QUERY = text(_BASE.format(join="", filter=""))
_QUERY_COLLECTION = text(
    _BASE.format(
        join="JOIN collection_documents cd ON cd.document_id = c.document_id",
        filter="AND cd.collection_id = :collection_id",
    )
)


def search(db: Session, user: User, q: str, collection_id: int | None = None) -> list[SearchResult]:
    if not q.strip():
        return []
    if collection_id is not None:
        params = {"user_id": user.id, "q": q, "collection_id": collection_id}
        rows = db.execute(_QUERY_COLLECTION, params).mappings().all()
    else:
        rows = db.execute(_QUERY, {"user_id": user.id, "q": q}).mappings().all()
    return [SearchResult(**row) for row in rows]
