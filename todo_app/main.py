"""A small persistent ToDo API backed by SQLite."""

from contextlib import asynccontextmanager, contextmanager
import os
from pathlib import Path
import sqlite3

from fastapi import FastAPI, HTTPException, Response, status
from pydantic import BaseModel, ConfigDict, Field, field_validator


class ItemInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    title: str = Field(min_length=1, max_length=200)
    description: str | None = None
    completed: bool = False

    @field_validator("title")
    @classmethod
    def clean_title(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Title must not be blank")
        return value


class Item(ItemInput):
    id: int


@contextmanager
def database():
    connection = sqlite3.connect(app.state.db_path, timeout=30)
    connection.row_factory = sqlite3.Row
    try:
        with connection:
            yield connection
    finally:
        connection.close()


@asynccontextmanager
async def lifespan(application: FastAPI):
    application.state.db_path = Path(os.getenv("DB_PATH", "data/todo.db"))
    application.state.db_path.parent.mkdir(parents=True, exist_ok=True)
    with database() as connection:
        connection.execute(
            """CREATE TABLE IF NOT EXISTS items (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                description TEXT,
                completed INTEGER NOT NULL DEFAULT 0 CHECK (completed IN (0, 1))
            )"""
        )
    yield


app = FastAPI(title="ToDo Service", version="1.0.0", lifespan=lifespan)


def find_item(connection: sqlite3.Connection, item_id: int) -> sqlite3.Row:
    item = connection.execute("SELECT * FROM items WHERE id = ?", (item_id,)).fetchone()
    if item is None:
        raise HTTPException(status_code=404, detail="Item not found")
    return item


@app.post("/items", response_model=Item, status_code=status.HTTP_201_CREATED)
def create_item(item: ItemInput):
    with database() as connection:
        cursor = connection.execute(
            "INSERT INTO items (title, description, completed) VALUES (?, ?, ?)",
            (item.title, item.description, item.completed),
        )
        return dict(find_item(connection, cursor.lastrowid))


@app.get("/items", response_model=list[Item])
def list_items():
    with database() as connection:
        return [dict(row) for row in connection.execute("SELECT * FROM items ORDER BY id")]


@app.get("/items/{item_id}", response_model=Item)
def get_item(item_id: int):
    with database() as connection:
        return dict(find_item(connection, item_id))


@app.put("/items/{item_id}", response_model=Item)
def replace_item(item_id: int, item: ItemInput):
    with database() as connection:
        cursor = connection.execute(
            "UPDATE items SET title = ?, description = ?, completed = ? WHERE id = ?",
            (item.title, item.description, item.completed, item_id),
        )
        if cursor.rowcount == 0:
            raise HTTPException(status_code=404, detail="Item not found")
        return dict(find_item(connection, item_id))


@app.delete("/items/{item_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_item(item_id: int):
    with database() as connection:
        cursor = connection.execute("DELETE FROM items WHERE id = ?", (item_id,))
        if cursor.rowcount == 0:
            raise HTTPException(status_code=404, detail="Item not found")
    return Response(status_code=status.HTTP_204_NO_CONTENT)
