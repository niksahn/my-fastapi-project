"""Short URL API backed by a persistent SQLite database."""

from contextlib import asynccontextmanager, contextmanager
import os
from pathlib import Path
import secrets
import sqlite3

from fastapi import FastAPI, HTTPException, Request, status
from fastapi.responses import RedirectResponse
from pydantic import BaseModel, HttpUrl


@contextmanager
def database():
    path = Path(os.getenv("DB_PATH", "data/shorturl.db"))
    path.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(path, timeout=30)
    connection.row_factory = sqlite3.Row
    try:
        with connection:
            yield connection
    finally:
        connection.close()


@asynccontextmanager
async def lifespan(app: FastAPI):
    with database() as connection:
        connection.execute(
            "CREATE TABLE IF NOT EXISTS links ("
            "short_id TEXT PRIMARY KEY, full_url TEXT NOT NULL)"
        )
    yield


app = FastAPI(title="Short URL Service", version="1.0.0", lifespan=lifespan)


class ShortenRequest(BaseModel):
    url: HttpUrl


class LinkInfo(BaseModel):
    short_id: str
    url: str


class ShortenResponse(LinkInfo):
    short_url: str


def find_link(short_id: str) -> dict:
    with database() as connection:
        row = connection.execute(
            "SELECT short_id, full_url FROM links WHERE short_id = ?", (short_id,)
        ).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="Short URL not found")
    return {"short_id": row["short_id"], "url": row["full_url"]}


@app.post("/shorten", response_model=ShortenResponse, status_code=status.HTTP_201_CREATED)
def shorten(payload: ShortenRequest, request: Request):
    full_url = str(payload.url)
    for _ in range(10):
        short_id = secrets.token_urlsafe(6)
        try:
            with database() as connection:
                connection.execute(
                    "INSERT INTO links (short_id, full_url) VALUES (?, ?)",
                    (short_id, full_url),
                )
        except sqlite3.IntegrityError:
            continue
        base_url = os.getenv("BASE_URL") or str(request.base_url)
        return {
            "short_id": short_id,
            "url": full_url,
            "short_url": f"{base_url.rstrip('/')}/{short_id}",
        }
    raise HTTPException(status_code=503, detail="Could not allocate a short identifier")


@app.get("/stats/{short_id}", response_model=LinkInfo)
def stats(short_id: str):
    return find_link(short_id)


@app.get("/{short_id}", response_class=RedirectResponse, status_code=307)
def redirect(short_id: str):
    return RedirectResponse(url=find_link(short_id)["url"], status_code=307)
