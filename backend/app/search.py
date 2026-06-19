from sqlalchemy import text

from app.db import engine

TSV_EXPR = "to_tsvector('english', text)"


def ensure_search_index():
    with engine.begin() as conn:
        conn.execute(
            text(
                f"ALTER TABLE chunks ADD COLUMN IF NOT EXISTS tsv tsvector "
                f"GENERATED ALWAYS AS ({TSV_EXPR}) STORED"
            )
        )
        conn.execute(text("CREATE INDEX IF NOT EXISTS chunks_tsv_idx ON chunks USING gin(tsv)"))
