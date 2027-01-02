import unicodedata
from typing import Annotated, Literal
from uuid import UUID

from pydantic import AfterValidator, BaseModel, EmailStr, SecretStr, StringConstraints

from app.schemas.text import user_text

# Some languages need these two invisible characters inside a name.
JOINERS = "\u200c\u200d"
# Korean fillers, which count as letters but look like nothing.
BLANK_LETTERS = "\u115f\u1160\u3164\uffa0"


def check_name(name: str) -> str:
    """Refuse names that look empty, or that hide characters to imitate someone else."""
    if any(is_hidden(c) for c in name) or not any(c.isalpha() for c in name):
        raise ValueError("a name needs a letter and no hidden characters")
    return name


def is_hidden(character: str) -> bool:
    is_control = unicodedata.category(character) in ("Cc", "Cf") and character not in JOINERS
    return is_control or character in BLANK_LETTERS


def check_password(password: SecretStr) -> SecretStr:
    """Refuse half characters, which JSON allows but nothing can hash."""
    try:
        password.get_secret_value().encode()
    except UnicodeEncodeError:
        # The original error would contain the password.
        raise ValueError("a password needs whole characters") from None
    return password


Email = Annotated[EmailStr, AfterValidator(str.lower)]
NewPassword = Annotated[
    SecretStr, StringConstraints(min_length=12, max_length=128), AfterValidator(check_password)
]
Password = Annotated[
    SecretStr, StringConstraints(min_length=1, max_length=128), AfterValidator(check_password)
]


class SignupRequest(BaseModel):
    name: Annotated[str, user_text(100), AfterValidator(check_name)]
    email: Email
    password: NewPassword
    accepts_privacy: Literal[True]


class LoginRequest(BaseModel):
    email: Email
    password: Password


class PasswordCheck(BaseModel):
    password: Password


class User(BaseModel):
    id: UUID
    name: str
    email: str
    is_admin: bool = False
    # A temporary account of the public demo.
    is_demo: bool = False


class Session(BaseModel):
    access_token: str
    user: User
    test_mode: bool
