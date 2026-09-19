from pydantic import BaseModel


class Book(BaseModel):
    title: str
    subject: str
    publisher: str
    author: str
    genre: str
    book_translator: str
    language: str
