from typing import Annotated, Literal
from uuid import UUID

from pydantic import AfterValidator, BaseModel, EmailStr, SecretStr, StringConstraints

from app.schemas.text import user_text

Email = Annotated[EmailStr, AfterValidator(str.lower)]
NewPassword = Annotated[SecretStr, StringConstraints(min_length=12, max_length=128)]


class SignupRequest(BaseModel):
    name: Annotated[str, user_text(100)]
    email: Email
    password: NewPassword
    accepts_privacy: Literal[True]


class LoginRequest(BaseModel):
    email: Email
    password: Annotated[SecretStr, StringConstraints(min_length=1, max_length=128)]


class PasswordCheck(BaseModel):
    password: Annotated[SecretStr, StringConstraints(min_length=1, max_length=128)]


class User(BaseModel):
    id: UUID
    name: str
    email: str
    is_admin: bool = False


class Session(BaseModel):
    access_token: str
    user: User
    test_mode: bool
