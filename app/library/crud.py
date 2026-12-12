import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.library.db_models import UserBookDB
from app.library.schemas import UserBookCreate, UserBookUpdate


def create_user_book(db: Session, user_book: UserBookCreate) -> UserBookDB:
    data = user_book.model_dump()
    data["user_id"] = uuid.UUID(data["user_id"])
    data["book_id"] = uuid.UUID(data["book_id"])
    db_user_book = UserBookDB(**data)
    db.add(db_user_book)
    db.commit()
    db.refresh(db_user_book)
    return db_user_book


def get_user_book(db: Session, user_book_id: uuid.UUID) -> UserBookDB | None:
    return db.get(UserBookDB, user_book_id)


def get_user_books(db: Session, skip: int = 0, limit: int = 100) -> list[UserBookDB]:
    return list(db.scalars(select(UserBookDB).offset(skip).limit(limit)))


def get_user_library(db: Session, user_id: uuid.UUID) -> list[UserBookDB]:
    return list(db.scalars(select(UserBookDB).where(UserBookDB.user_id == user_id)))


def update_user_book(db: Session, user_book_id: uuid.UUID, user_book: UserBookUpdate) -> UserBookDB | None:
    db_user_book = db.get(UserBookDB, user_book_id)
    if not db_user_book:
        return None
    for key, value in user_book.model_dump(exclude_unset=True).items():
        setattr(db_user_book, key, value)
    db.commit()
    db.refresh(db_user_book)
    return db_user_book


def delete_user_book(db: Session, user_book_id: uuid.UUID) -> bool:
    db_user_book = db.get(UserBookDB, user_book_id)
    if not db_user_book:
        return False
    db.delete(db_user_book)
    db.commit()
    return True
