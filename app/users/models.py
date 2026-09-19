from pydantic import BaseModel, EmailStr


class User(BaseModel):
    username: str
    phone_number: str
    first_name: str
    last_name: str
    birthday: str
    email: EmailStr


class Author(BaseModel):
    user: User | None
    first_name: str
    last_name: str
    language: str


class Publisher(BaseModel):
    name: str
