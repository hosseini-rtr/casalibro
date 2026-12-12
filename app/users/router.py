import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.auth.dependencies import get_current_active_user
from app.users import crud
from app.users.schemas import (
    UserCreate, UserUpdate, UserResponse,
    AuthorCreate, AuthorUpdate, AuthorResponse,
    PublisherCreate, PublisherUpdate, PublisherResponse,
)
from app.users.db_models import UserDB

router = APIRouter(prefix="/users", tags=["users"])


# ── User endpoints ───────────────────────────────────────────────────────────

@router.post("", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
def create_user(user: UserCreate, db: Session = Depends(get_db)):
    """Create a new user (admin only in production)."""
    existing = crud.get_user_by_username(db, user.username)
    if existing:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Username already registered")
    return crud.create_user(db, user)


@router.get("", response_model=list[UserResponse])
def list_users(skip: int = 0, limit: int = 100, db: Session = Depends(get_db)):
    return crud.get_users(db, skip=skip, limit=limit)


@router.get("/me", response_model=UserResponse)
def get_current_user_profile(current_user: UserDB = Depends(get_current_active_user)):
    """Get current authenticated user's profile."""
    return current_user


@router.patch("/me", response_model=UserResponse)
def update_current_user(user: UserUpdate, db: Session = Depends(get_db), current_user: UserDB = Depends(get_current_active_user)):
    """Update current user's profile."""
    updated = crud.update_user(db, current_user.id, user)
    if not updated:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    return updated


@router.delete("/me", status_code=status.HTTP_204_NO_CONTENT)
def delete_current_user(db: Session = Depends(get_db), current_user: UserDB = Depends(get_current_active_user)):
    """Delete current user's account."""
    if not crud.delete_user(db, current_user.id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")


# ── Author endpoints ─────────────────────────────────────────────────────────

@router.post("/authors", response_model=AuthorResponse, status_code=status.HTTP_201_CREATED)
def create_author(author: AuthorCreate, db: Session = Depends(get_db)):
    return crud.create_author(db, author)


@router.get("/authors", response_model=list[AuthorResponse])
def list_authors(skip: int = 0, limit: int = 100, db: Session = Depends(get_db)):
    return crud.get_authors(db, skip=skip, limit=limit)


@router.get("/authors/{author_id}", response_model=AuthorResponse)
def get_author(author_id: uuid.UUID, db: Session = Depends(get_db)):
    author = crud.get_author(db, author_id)
    if not author:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Author not found")
    return author


@router.patch("/authors/{author_id}", response_model=AuthorResponse)
def update_author(author_id: uuid.UUID, author: AuthorUpdate, db: Session = Depends(get_db)):
    updated = crud.update_author(db, author_id, author)
    if not updated:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Author not found")
    return updated


@router.delete("/authors/{author_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_author(author_id: uuid.UUID, db: Session = Depends(get_db)):
    if not crud.delete_author(db, author_id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Author not found")


# ── Publisher endpoints ──────────────────────────────────────────────────────

@router.post("/publishers", response_model=PublisherResponse, status_code=status.HTTP_201_CREATED)
def create_publisher(publisher: PublisherCreate, db: Session = Depends(get_db)):
    return crud.create_publisher(db, publisher)


@router.get("/publishers", response_model=list[PublisherResponse])
def list_publishers(skip: int = 0, limit: int = 100, db: Session = Depends(get_db)):
    return crud.get_publishers(db, skip=skip, limit=limit)


@router.get("/publishers/{publisher_id}", response_model=PublisherResponse)
def get_publisher(publisher_id: uuid.UUID, db: Session = Depends(get_db)):
    publisher = crud.get_publisher(db, publisher_id)
    if not publisher:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Publisher not found")
    return publisher


@router.patch("/publishers/{publisher_id}", response_model=PublisherResponse)
def update_publisher(publisher_id: uuid.UUID, publisher: PublisherUpdate, db: Session = Depends(get_db)):
    updated = crud.update_publisher(db, publisher_id, publisher)
    if not updated:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Publisher not found")
    return updated


@router.delete("/publishers/{publisher_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_publisher(publisher_id: uuid.UUID, db: Session = Depends(get_db)):
    if not crud.delete_publisher(db, publisher_id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Publisher not found")


# ── User by ID ──────────────────────────────────────────────────────────────
# Keep these after the collection routes (/authors, /publishers): otherwise
# "/users/{user_id}" would capture those paths and fail UUID validation.

@router.get("/{user_id}", response_model=UserResponse)
def get_user(user_id: uuid.UUID, db: Session = Depends(get_db)):
    user = crud.get_user(db, user_id)
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    return user


@router.patch("/{user_id}", response_model=UserResponse)
def update_user(user_id: uuid.UUID, user: UserUpdate, db: Session = Depends(get_db)):
    """Update user by ID (admin only in production)."""
    updated = crud.update_user(db, user_id, user)
    if not updated:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    return updated


@router.delete("/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_user(user_id: uuid.UUID, db: Session = Depends(get_db)):
    """Delete user by ID (admin only in production)."""
    if not crud.delete_user(db, user_id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
