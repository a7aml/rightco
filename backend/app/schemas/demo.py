from typing import Literal

from pydantic import BaseModel

from app.schemas.interview import Alignment


class DemoChat(BaseModel):
    """A private chat that is already open. The visitor is the receiver."""

    # The email address of a Sample person.
    sender: str
    introduction: str
    sender_brings: str
    receiver_brings: str
    alignment: Alignment
    sender_summary: str
    receiver_summary: str
    # Who wrote it, how many hours ago, and the text.
    messages: list[tuple[Literal["sender", "receiver"], int, str]]
    unread: int


class DemoRequest(BaseModel):
    """A request that waits for the visitor."""

    sender: str
    introduction: str
    sender_brings: str
    receiver_brings: str
    concern: str
    question: str
    # What Maya can answer to the question.
    answer: str


class DemoStart(BaseModel):
    """What every new demo begins with."""

    chat: DemoChat
    requests: list[DemoRequest]
