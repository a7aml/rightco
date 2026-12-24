from typing import Annotated, Literal

from pydantic import BaseModel, StringConstraints

MAX_MESSAGE_LENGTH = 4000

Status = Literal["active", "stopped", "completed"]


class Message(BaseModel):
    id: int
    role: Literal["user", "agent"]
    content: str


class NewMessage(BaseModel):
    content: Annotated[
        str,
        StringConstraints(
            strip_whitespace=True,
            min_length=1,
            max_length=MAX_MESSAGE_LENGTH,
            pattern=r"^[^\x00]*$",
        ),
    ]


class ConversationView(BaseModel):
    id: str
    status: Status
    messages: list[Message]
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
