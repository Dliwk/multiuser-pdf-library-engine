import logging
import time
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI
from fastapi.staticfiles import StaticFiles
from sqlalchemy.exc import OperationalError

from app.auth.deps import get_current_user
from app.db import Base, engine
from app.logging_conf import setup_logging
from app.models import User
from app.routes import auth_routes, collections, documents, search, web
from app.schemas import UserOut
from app.search import ensure_search_index

setup_logging()
logger = logging.getLogger(__name__)


def init_db():
    for attempt in range(10):
        try:
            Base.metadata.create_all(bind=engine)
            ensure_search_index()
            return
        except OperationalError:
            logger.warning("database not ready, retrying (%s)", attempt + 1)
            time.sleep(2)
    raise RuntimeError("could not connect to the database")


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield


app = FastAPI(title="PDF Library Engine", lifespan=lifespan)

app.mount("/static", StaticFiles(directory="app/static"), name="static")

app.include_router(auth_routes.router, prefix="/api")
app.include_router(documents.router, prefix="/api")
app.include_router(collections.router, prefix="/api")
app.include_router(search.router, prefix="/api")
app.include_router(web.router)


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/api/me", response_model=UserOut)
def me(user: User = Depends(get_current_user)):
    return user
