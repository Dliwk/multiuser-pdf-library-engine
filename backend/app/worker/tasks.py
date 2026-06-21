import html
import logging
import os

from app.config import settings
from app.db import SessionLocal
from app.models import Chunk, Document
from app.services.pdf import extract_pages

logger = logging.getLogger(__name__)


def process_document(document_id: int):
    logger.info("task started: process_document(%s)", document_id)
    db = SessionLocal()
    try:
        doc = db.get(Document, document_id)
        if doc is None:
            logger.warning("document %s not found", document_id)
            return

        doc.status = "processing"
        db.commit()
        logger.info("processing document %s", document_id)

        path = os.path.join(settings.storage_dir, str(doc.user_id), f"{doc.id}.pdf")
        pages = extract_pages(path)

        for page_no, paragraphs in enumerate(pages, start=1):
            for para_no, text in enumerate(paragraphs, start=1):
                db.add(
                    Chunk(
                        document_id=doc.id,
                        user_id=doc.user_id,
                        page_no=page_no,
                        para_no=para_no,
                        text=html.escape(text),
                    )
                )

        doc.page_count = len(pages)
        doc.status = "ready"
        db.commit()
        logger.info("document %s ready (%s pages)", document_id, len(pages))
    except Exception as e:
        db.rollback()
        doc = db.get(Document, document_id)
        if doc is not None:
            doc.status = "error"
            doc.error = str(e)
            db.commit()
        logger.error("failed to process document %s: %s", document_id, e)
    finally:
        db.close()
