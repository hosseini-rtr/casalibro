import uuid
from datetime import date
from pydantic import BaseModel, ConfigDict, field_serializer

from app.library.db_models import ReadingStatus


class UserBookCreate(BaseModel):
    user_id: str
    book_id: str
    status: ReadingStatus = ReadingStatus.WANT_TO_READ
    rating: int | None = None
    notes: str | None = None
    started_at: date | None = None
    finished_at: date | None = None


class UserBookUpdate(BaseModel):
    status: ReadingStatus | None = None
    rating: int | None = None
    notes: str | None = None
    started_at: date | None = None
    finished_at: date | None = None


class UserBookResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    user_id: uuid.UUID
    book_id: uuid.UUID
    status: ReadingStatus
    rating: int | None
    notes: str | None
    started_at: date | None
    finished_at: date | None

    @field_serializer("id", "user_id", "book_id")
    def serialize_uuid(self, v: uuid.UUID) -> str:
        return str(v)
