from fastapi import Depends, FastAPI
from fastapi.staticfiles import StaticFiles

from app.auth.deps import get_current_user
from app.db import Base, engine
from app.models import User
from app.routes import auth_routes, documents, search, web
from app.schemas import UserOut
from app.search import ensure_search_index

app = FastAPI(title="PDF Library Engine")

Base.metadata.create_all(bind=engine)
ensure_search_index()

app.mount("/static", StaticFiles(directory="app/static"), name="static")

app.include_router(auth_routes.router, prefix="/api")
app.include_router(documents.router, prefix="/api")
app.include_router(search.router, prefix="/api")
app.include_router(web.router)


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/api/me", response_model=UserOut)
def me(user: User = Depends(get_current_user)):
    return user
