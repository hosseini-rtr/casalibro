import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.books.db_models import BookDB
from app.books.schemas import BookCreate, BookUpdate


def _normalize_ids(data: dict) -> dict:
    """Turn UUID strings from the schema into UUID objects for the model."""
    for key in ("author_id", "publisher_id"):
        value = data.get(key)
        if isinstance(value, str):
            data[key] = uuid.UUID(value) if value else None
    return data


def create_book(db: Session, book: BookCreate) -> BookDB:
    db_book = BookDB(**_normalize_ids(book.model_dump()))
    db.add(db_book)
    db.commit()
    db.refresh(db_book)
    return db_book


def get_book(db: Session, book_id: uuid.UUID) -> BookDB | None:
    return db.get(BookDB, book_id)


def get_books(db: Session, skip: int = 0, limit: int = 100) -> list[BookDB]:
    return list(db.scalars(select(BookDB).offset(skip).limit(limit)))


def search_books(db: Session, query: str) -> list[BookDB]:
    return list(db.scalars(select(BookDB).where(BookDB.title.ilike(f"%{query}%"))))


def update_book(db: Session, book_id: uuid.UUID, book: BookUpdate) -> BookDB | None:
    db_book = db.get(BookDB, book_id)
    if not db_book:
        return None
    for key, value in _normalize_ids(book.model_dump(exclude_unset=True)).items():
        setattr(db_book, key, value)
    db.commit()
    db.refresh(db_book)
    return db_book


def delete_book(db: Session, book_id: uuid.UUID) -> bool:
    db_book = db.get(BookDB, book_id)
    if not db_book:
        return False
    db.delete(db_book)
    db.commit()
    return True
