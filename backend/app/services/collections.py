from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Collection, Document, User
from app.services.documents import get_document


def create_collection(db: Session, user: User, name: str) -> Collection:
    coll = Collection(user_id=user.id, name=name)
    db.add(coll)
    db.commit()
    db.refresh(coll)
    return coll


def list_collections(db: Session, user: User) -> list[Collection]:
    return list(
        db.scalars(
            select(Collection)
            .where(Collection.user_id == user.id)
            .order_by(Collection.created_at.desc())
        ).all()
    )


def get_collection(db: Session, user: User, coll_id: int) -> Collection | None:
    coll = db.get(Collection, coll_id)
    if coll is None or coll.user_id != user.id:
        return None
    return coll


def remove_collection(db: Session, user: User, coll_id: int) -> bool:
    coll = get_collection(db, user, coll_id)
    if coll is None:
        return False
    db.delete(coll)
    db.commit()
    return True


def add_document(db: Session, user: User, coll_id: int, doc_id: int) -> bool:
    coll = get_collection(db, user, coll_id)
    doc = get_document(db, user, doc_id)
    if coll is None or doc is None:
        return False
    if doc not in coll.documents:
        coll.documents.append(doc)
        db.commit()
    return True


def remove_document(db: Session, user: User, coll_id: int, doc_id: int) -> bool:
    coll = get_collection(db, user, coll_id)
    doc = get_document(db, user, doc_id)
    if coll is None or doc is None:
        return False
    if doc in coll.documents:
        coll.documents.remove(doc)
        db.commit()
    return True
