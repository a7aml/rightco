from typing import Annotated, Literal
from uuid import UUID

from pydantic import BaseModel

from app.schemas.knowledge import Topic
from app.schemas.text import limited


class InterviewResult(BaseModel):
    """The very short summary that both people read."""

    alignment: Literal["aligned", "partly", "not_aligned"]
    summary: Annotated[str, limited(500, min_length=1)]


class InterviewTurn(BaseModel):
    """What the model must return. Field order matters: it decides before it replies."""

    next_move: Literal["ask", "finish"]
    reply: Annotated[str, limited(2000, min_length=1)]
    result: InterviewResult | None


class Interview(BaseModel):
    connection_id: UUID
    is_open: bool
    founder: dict[Topic, str]
    candidate: dict[Topic, str]
