import uuid
from typing import Optional

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.users.db_models import UserDB, AuthorDB, PublisherDB, AuthProvider
from app.users.schemas import UserCreate, UserUpdate, AuthorCreate, AuthorUpdate, PublisherCreate, PublisherUpdate, UserCreateGoogle
from app.auth.security import hash_password, hash_refresh_token, verify_password


# ── User CRUD ────────────────────────────────────────────────────────────────


def create_user(db: Session, user: UserCreate) -> UserDB:
    """Create a new local user with hashed password."""
    db_user = UserDB(
        **user.model_dump(exclude={"password"}),
        password_hash=hash_password(user.password),
        auth_provider=AuthProvider.LOCAL,
    )
    db.add(db_user)
    db.commit()
    db.refresh(db_user)
    return db_user


def create_google_user(db: Session, user: UserCreateGoogle) -> UserDB:
    """Create a new user from Google OAuth data."""
    db_user = UserDB(
        username=user.username,
        email=user.email,
        first_name=user.first_name,
        last_name=user.last_name,
        google_id=user.google_id,
        auth_provider=AuthProvider.GOOGLE,
        is_verified=user.verified_email if hasattr(user, 'verified_email') else True,
        avatar_url=user.avatar_url,
    )
    db.add(db_user)
    db.commit()
    db.refresh(db_user)
    return db_user


def get_user(db: Session, user_id: uuid.UUID | str) -> UserDB | None:
    if isinstance(user_id, str):
        user_id = uuid.UUID(user_id)
    return db.get(UserDB, user_id)


def get_user_by_username(db: Session, username: str) -> UserDB | None:
    return db.scalar(select(UserDB).where(UserDB.username == username))


def get_user_by_email(db: Session, email: str) -> UserDB | None:
    return db.scalar(select(UserDB).where(UserDB.email == email))


def get_user_by_google_id(db: Session, google_id: str) -> UserDB | None:
    return db.scalar(select(UserDB).where(UserDB.google_id == google_id))


def get_user_by_email_or_username(db: Session, identifier: str) -> UserDB | None:
    """Get user by email or username (for login)."""
    return db.scalar(
        select(UserDB).where(
            (UserDB.email == identifier) | (UserDB.username == identifier)
        )
    )


def get_users(db: Session, skip: int = 0, limit: int = 100) -> list[UserDB]:
    return list(db.scalars(select(UserDB).offset(skip).limit(limit)))


def update_user(db: Session, user_id: uuid.UUID, user: UserUpdate) -> UserDB | None:
    db_user = db.get(UserDB, user_id)
    if not db_user:
        return None

    update_data = user.model_dump(exclude_unset=True)

    # Hash password if provided
    if "password" in update_data:
        update_data["password_hash"] = hash_password(update_data.pop("password"))

    for key, value in update_data.items():
        setattr(db_user, key, value)

    db.commit()
    db.refresh(db_user)
    return db_user


def update_user_refresh_token(db: Session, user_id: uuid.UUID, refresh_token: str | None) -> UserDB | None:
    """Update user's stored refresh token hash."""
    db_user = db.get(UserDB, user_id)
    if not db_user:
        return None

    if refresh_token:
        db_user.refresh_token_hash = hash_refresh_token(refresh_token)
    else:
        db_user.refresh_token_hash = None

    db.commit()
    db.refresh(db_user)
    return db_user


def verify_user_password(db: Session, user_id: uuid.UUID, password: str) -> bool:
    """Verify user's password."""
    db_user = db.get(UserDB, user_id)
    if not db_user or not db_user.password_hash:
        return False
    return verify_password(password, db_user.password_hash)


def delete_user(db: Session, user_id: uuid.UUID) -> bool:
    db_user = db.get(UserDB, user_id)
    if not db_user:
        return False
    db.delete(db_user)
    db.commit()
    return True


# ── Author CRUD ──────────────────────────────────────────────────────────────

def create_author(db: Session, author: AuthorCreate) -> AuthorDB:
    data = author.model_dump()
    if isinstance(data.get("user_id"), str):
        data["user_id"] = uuid.UUID(data["user_id"]) if data["user_id"] else None
    db_author = AuthorDB(**data)
    db.add(db_author)
    db.commit()
    db.refresh(db_author)
    return db_author


def get_author(db: Session, author_id: uuid.UUID) -> AuthorDB | None:
    return db.get(AuthorDB, author_id)


def get_authors(db: Session, skip: int = 0, limit: int = 100) -> list[AuthorDB]:
    return list(db.scalars(select(AuthorDB).offset(skip).limit(limit)))


def update_author(db: Session, author_id: uuid.UUID, author: AuthorUpdate) -> AuthorDB | None:
    db_author = db.get(AuthorDB, author_id)
    if not db_author:
        return None
    for key, value in author.model_dump(exclude_unset=True).items():
        if key == "user_id" and isinstance(value, str):
            value = uuid.UUID(value) if value else None
        setattr(db_author, key, value)
    db.commit()
    db.refresh(db_author)
    return db_author


def delete_author(db: Session, author_id: uuid.UUID) -> bool:
    db_author = db.get(AuthorDB, author_id)
    if not db_author:
        return False
    db.delete(db_author)
    db.commit()
    return True


# ── Publisher CRUD ───────────────────────────────────────────────────────────

def create_publisher(db: Session, publisher: PublisherCreate) -> PublisherDB:
    db_publisher = PublisherDB(**publisher.model_dump())
    db.add(db_publisher)
    db.commit()
    db.refresh(db_publisher)
    return db_publisher


def get_publisher(db: Session, publisher_id: uuid.UUID) -> PublisherDB | None:
    return db.get(PublisherDB, publisher_id)


def get_publishers(db: Session, skip: int = 0, limit: int = 100) -> list[PublisherDB]:
    return list(db.scalars(select(PublisherDB).offset(skip).limit(limit)))


def update_publisher(db: Session, publisher_id: uuid.UUID, publisher: PublisherUpdate) -> PublisherDB | None:
    db_publisher = db.get(PublisherDB, publisher_id)
    if not db_publisher:
        return None
    for key, value in publisher.model_dump(exclude_unset=True).items():
        setattr(db_publisher, key, value)
    db.commit()
    db.refresh(db_publisher)
    return db_publisher


def delete_publisher(db: Session, publisher_id: uuid.UUID) -> bool:
    db_publisher = db.get(PublisherDB, publisher_id)
    if not db_publisher:
        return False
    db.delete(db_publisher)
    db.commit()
    return True