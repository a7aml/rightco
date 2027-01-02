from datetime import datetime
from typing import Annotated, Literal

from pydantic import BaseModel, Field

from app.schemas.handover import Handover
from app.schemas.knowledge import Topic
from app.schemas.text import user_text

MAX_MESSAGE_LENGTH = 4000

Status = Literal["active", "stopped", "completed"]


class ProfileChange(BaseModel):
    id: int
    topic: Topic
    summary: str
    undone: bool


class Message(BaseModel):
    id: int
    role: Literal["user", "agent"]
    content: str
    changes: list[ProfileChange] = []
    handover: Handover = "none"
    # What a question from the agent is about.
    asked_topic: Topic | None = Field(default=None, exclude=True)
    # Only in the demo: what the sample founder Maya could answer.
    suggested_answer: str | None = None


class NewMessage(BaseModel):
    content: Annotated[str, user_text(MAX_MESSAGE_LENGTH)]


class ConversationView(BaseModel):
    id: str
    status: Status
    messages: list[Message]
    has_more: bool


class ChatSummary(BaseModel):
    id: str
    # The user's first message, or nothing when they have not written yet.
    title: str | None
    created_at: datetime


class ChatList(BaseModel):
    chats: list[ChatSummary]
    has_more: bool


class Reply(BaseModel):
    status: Status
    message: Message


class TextEvent(BaseModel):
    type: Literal["text"] = "text"
    text: str


class DoneEvent(BaseModel):
    type: Literal["done"] = "done"
    reply: Reply


class ErrorEvent(BaseModel):
    type: Literal["error"] = "error"
    error: str


ReplyEvent = TextEvent | DoneEvent | ErrorEvent
