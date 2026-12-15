import uuid
from typing import TYPE_CHECKING

from sqlalchemy import String, Text, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base

if TYPE_CHECKING:
    from app.library.db_models import UserBookDB
    from app.users.db_models import AuthorDB, PublisherDB


class BookDB(Base):
    __tablename__ = "books"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    subject: Mapped[str | None] = mapped_column(String(100), nullable=True)
    genre: Mapped[str | None] = mapped_column(String(50), nullable=True)
    language: Mapped[str] = mapped_column(String(50), default="en")
    translator: Mapped[str | None] = mapped_column(String(100), nullable=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)

    author_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("authors.id"), nullable=False)
    publisher_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("publishers.id"), nullable=True)

    author: Mapped["AuthorDB"] = relationship(back_populates="books")
    publisher: Mapped["PublisherDB | None"] = relationship(back_populates="books")
    library_entries: Mapped[list["UserBookDB"]] = relationship(back_populates="book", cascade="all, delete-orphan")
