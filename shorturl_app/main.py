import os
import secrets
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlparse

from fastapi import FastAPI, HTTPException, Request, status
from fastapi.responses import RedirectResponse
from pydantic import BaseModel, HttpUrl
from sqlalchemy import DateTime, String, create_engine
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, sessionmaker

DATA_DIR = Path(os.getenv("DATA_DIR", "/app/data"))
DATA_DIR.mkdir(parents=True, exist_ok=True)
DATABASE_URL = os.getenv("DATABASE_URL", f"sqlite:///{DATA_DIR / 'shorturl.db'}")
engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)

class Base(DeclarativeBase):
    pass

class Link(Base):
    __tablename__ = "links"
    short_id: Mapped[str] = mapped_column(String(20), primary_key=True, index=True)
    full_url: Mapped[str] = mapped_column(String(2048), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)

class ShortenRequest(BaseModel):
    url: HttpUrl

class ShortenResponse(BaseModel):
    short_id: str
    short_url: str
    full_url: str

@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    yield

app = FastAPI(title="Short URL API", version="1.0.0", lifespan=lifespan)

@app.get("/health")
def health():
    return {"status": "ok"}

@app.post("/shorten", response_model=ShortenResponse, status_code=status.HTTP_201_CREATED)
def shorten(payload: ShortenRequest, request: Request):
    full_url = str(payload.url)
    parsed = urlparse(full_url)
    if parsed.scheme not in {"http", "https"} or not parsed.netloc:
        raise HTTPException(status_code=422, detail="Only valid HTTP(S) URLs are supported")
    with SessionLocal() as db:
        for _ in range(10):
            short_id = secrets.token_urlsafe(6).replace("-", "").replace("_", "")[:8]
            if db.get(Link, short_id) is None:
                break
        else:
            raise HTTPException(status_code=503, detail="Could not allocate a short ID")
        db.add(Link(short_id=short_id, full_url=full_url))
        db.commit()
    base = str(request.base_url).rstrip("/")
    return ShortenResponse(short_id=short_id, short_url=f"{base}/{short_id}", full_url=full_url)

@app.get("/stats/{short_id}")
def stats(short_id: str):
    with SessionLocal() as db:
        link = db.get(Link, short_id)
        if link is None:
            raise HTTPException(status_code=404, detail="Short URL not found")
        return {"short_id": link.short_id, "full_url": link.full_url, "created_at": link.created_at.isoformat()}

@app.get("/{short_id}")
def redirect_to_url(short_id: str):
    with SessionLocal() as db:
        link = db.get(Link, short_id)
        if link is None:
            raise HTTPException(status_code=404, detail="Short URL not found")
        target = link.full_url
    return RedirectResponse(url=target, status_code=status.HTTP_307_TEMPORARY_REDIRECT)
