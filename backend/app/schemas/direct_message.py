from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field

from app.schemas.cofounder import Person


class DirectMessage(BaseModel):
    id: int
    is_mine: bool
    content: str
    created_at: datetime


class DirectMessages(BaseModel):
    messages: list[DirectMessage]
    has_more: bool


class DirectChat(BaseModel):
    """One row in the list of chats."""

    connection_id: UUID
    person: Person
    last_message: DirectMessage | None
    unread: int


class ReadUpTo(BaseModel):
    message_id: int = Field(ge=1, lt=2**63)
