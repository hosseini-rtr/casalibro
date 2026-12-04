import uuid

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.library import crud
from app.library.schemas import UserBookCreate, UserBookUpdate, UserBookResponse

router = APIRouter(prefix="/library", tags=["library"])


@router.post("", response_model=UserBookResponse, status_code=201)
def add_to_library(user_book: UserBookCreate, db: Session = Depends(get_db)):
    return crud.create_user_book(db, user_book)


@router.get("", response_model=list[UserBookResponse])
def list_library_entries(skip: int = 0, limit: int = 100, db: Session = Depends(get_db)):
    return crud.get_user_books(db, skip=skip, limit=limit)


@router.get("/user/{user_id}", response_model=list[UserBookResponse])
def get_user_library(user_id: uuid.UUID, db: Session = Depends(get_db)):
    return crud.get_user_library(db, user_id)


@router.get("/{entry_id}", response_model=UserBookResponse)
def get_library_entry(entry_id: uuid.UUID, db: Session = Depends(get_db)):
    entry = crud.get_user_book(db, entry_id)
    if not entry:
        raise HTTPException(status_code=404, detail="Library entry not found")
    return entry


@router.patch("/{entry_id}", response_model=UserBookResponse)
def update_library_entry(entry_id: uuid.UUID, user_book: UserBookUpdate, db: Session = Depends(get_db)):
    updated = crud.update_user_book(db, entry_id, user_book)
    if not updated:
        raise HTTPException(status_code=404, detail="Library entry not found")
    return updated


@router.delete("/{entry_id}", status_code=204)
def remove_from_library(entry_id: uuid.UUID, db: Session = Depends(get_db)):
    if not crud.delete_user_book(db, entry_id):
        raise HTTPException(status_code=404, detail="Library entry not found")
