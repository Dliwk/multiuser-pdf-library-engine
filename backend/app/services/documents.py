import logging
import os

from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from app.config import settings
from app.models import Chunk, Document, User, collection_documents
from app.queue import task_queue
from app.worker.tasks import process_document

logger = logging.getLogger(__name__)


def _path(user_id: int, doc_id: int) -> str:
    return os.path.join(settings.storage_dir, str(user_id), f"{doc_id}.pdf")


def save_document(db: Session, user: User, filename: str, data: bytes) -> Document:
    doc = Document(user_id=user.id, filename=filename, size=len(data))
    db.add(doc)
    db.commit()
    db.refresh(doc)

    user_dir = os.path.join(settings.storage_dir, str(user.id))
    os.makedirs(user_dir, exist_ok=True)
    with open(_path(user.id, doc.id), "wb") as f:
        f.write(data)

    logger.info("user %s uploaded document %s (%s, %s bytes)", user.id, doc.id, filename, len(data))
    task_queue.enqueue(process_document, doc.id)
    logger.info("enqueued processing task for document %s", doc.id)
    return doc


def list_documents(
    db: Session, user: User, limit: int | None = None, offset: int = 0
) -> list[Document]:
    query = (
        select(Document)
        .where(Document.user_id == user.id)
        .order_by(Document.created_at.desc())
        .offset(offset)
    )
    if limit is not None:
        query = query.limit(limit)
    return list(db.scalars(query).all())


def count_documents(db: Session, user: User) -> int:
    return db.scalar(
        select(func.count()).select_from(Document).where(Document.user_id == user.id)
    ) or 0


def get_document(db: Session, user: User, doc_id: int) -> Document | None:
    doc = db.get(Document, doc_id)
    if doc is None or doc.user_id != user.id:
        return None
    return doc


def remove_document(db: Session, user: User, doc_id: int) -> bool:
    doc = get_document(db, user, doc_id)
    if doc is None:
        return False
    db.execute(delete(Chunk).where(Chunk.document_id == doc.id))
    db.execute(delete(collection_documents).where(collection_documents.c.document_id == doc.id))
    db.delete(doc)
    db.commit()
    path = _path(user.id, doc_id)
    if os.path.exists(path):
        os.remove(path)
    return True


def document_file(user: User, doc_id: int) -> str | None:
    path = _path(user.id, doc_id)
    return path if os.path.exists(path) else None
