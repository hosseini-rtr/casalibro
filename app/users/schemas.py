import uuid
from datetime import date
from typing import Optional
from pydantic import BaseModel, EmailStr, ConfigDict, Field, field_serializer


# ── User Schemas ──────────────────────────────────────────────────────────────

class UserCreate(BaseModel):
    username: str = Field(min_length=3, max_length=50, pattern=r"^[a-zA-Z0-9_]+$")
    phone_number: str | None = Field(default=None, pattern=r"^\+?[1-9]\d{1,14}$")
    first_name: str = Field(min_length=1, max_length=50)
    last_name: str = Field(min_length=1, max_length=50)
    birthday: date | None = None
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)


class UserCreateGoogle(BaseModel):
    """Schema for creating user from Google OAuth"""
    google_id: str
    email: EmailStr
    username: str
    first_name: str
    last_name: str
    avatar_url: str | None = None


class UserUpdate(BaseModel):
    username: str | None = Field(default=None, min_length=3, max_length=50, pattern=r"^[a-zA-Z0-9_]+$")
    phone_number: str | None = Field(default=None, pattern=r"^\+?[1-9]\d{1,14}$")
    first_name: str | None = Field(default=None, min_length=1, max_length=50)
    last_name: str | None = Field(default=None, min_length=1, max_length=50)
    birthday: date | None = None
    email: EmailStr | None = None


class UserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    username: str
    phone_number: str | None
    first_name: str
    last_name: str
    birthday: date | None
    email: str
    auth_provider: str
    is_verified: bool
    avatar_url: str | None

    @field_serializer("id")
    def serialize_id(self, v: uuid.UUID) -> str:
        return str(v)


class UserLogin(BaseModel):
    username: str
    password: str


# ── Auth Schemas ──────────────────────────────────────────────────────────────

class Token(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int  # seconds


class TokenPayload(BaseModel):
    sub: str  # user ID
    username: str
    email: str
    auth_provider: str
    exp: int
    iat: int
    type: str  # "access" or "refresh"


class RefreshTokenRequest(BaseModel):
    refresh_token: str


class GoogleAuthRequest(BaseModel):
    """Request to initiate Google OAuth flow"""
    redirect_url: str | None = None


class GoogleCallbackRequest(BaseModel):
    """Request for Google OAuth callback (for API clients)"""
    code: str
    state: str | None = None


class MessageResponse(BaseModel):
    message: str


# ── Author Schemas ────────────────────────────────────────────────────────────

class AuthorCreate(BaseModel):
    first_name: str = Field(min_length=1, max_length=50)
    last_name: str = Field(min_length=1, max_length=50)
    language: str | None = Field(default=None, max_length=50)
    user_id: str | None = None


class AuthorUpdate(BaseModel):
    first_name: str | None = Field(default=None, min_length=1, max_length=50)
    last_name: str | None = Field(default=None, min_length=1, max_length=50)
    language: str | None = Field(default=None, max_length=50)
    user_id: str | None = None


class AuthorResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    first_name: str
    last_name: str
    language: str | None
    user_id: uuid.UUID | None

    @field_serializer("id", "user_id")
    def serialize_uuid(self, v: uuid.UUID | None) -> str | None:
        return str(v) if v else None


# ── Publisher Schemas ─────────────────────────────────────────────────────────

class PublisherCreate(BaseModel):
    name: str = Field(min_length=1, max_length=100)


class PublisherUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=100)


class PublisherResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    name: str

    @field_serializer("id")
    def serialize_id(self, v: uuid.UUID) -> str:
        return str(v)