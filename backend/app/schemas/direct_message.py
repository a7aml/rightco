from pydantic import BaseModel


class DirectMessage(BaseModel):
    id: int
    is_mine: bool
    content: str


class DirectMessages(BaseModel):
    messages: list[DirectMessage]
    has_more: bool
