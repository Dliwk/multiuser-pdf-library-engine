from fastapi import Depends, FastAPI

from app.auth.deps import get_current_user
from app.db import Base, engine
from app.models import User
from app.routes import auth_routes, documents
from app.schemas import UserOut

app = FastAPI(title="PDF Library Engine")

Base.metadata.create_all(bind=engine)

app.include_router(auth_routes.router)
app.include_router(documents.router)


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/me", response_model=UserOut)
def me(user: User = Depends(get_current_user)):
    return user
