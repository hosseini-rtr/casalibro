import uuid
from pydantic import BaseModel, ConfigDict, field_serializer


class BookCreate(BaseModel):
    title: str
    subject: str | None = None
    genre: str | None = None
    language: str = "en"
    translator: str | None = None
    description: str | None = None
    author_id: str
    publisher_id: str | None = None


class BookUpdate(BaseModel):
    title: str | None = None
    subject: str | None = None
    genre: str | None = None
    language: str | None = None
    translator: str | None = None
    description: str | None = None
    author_id: str | None = None
    publisher_id: str | None = None


class BookResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    title: str
    subject: str | None
    genre: str | None
    language: str
    translator: str | None
    description: str | None
    author_id: uuid.UUID
    publisher_id: uuid.UUID | None

    @field_serializer("id", "author_id", "publisher_id")
    def serialize_uuid(self, v: uuid.UUID | None) -> str | None:
        return str(v) if v else None
