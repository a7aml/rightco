from typing import Annotated, Literal
from uuid import UUID

from pydantic import BaseModel

from app.schemas.knowledge import Topic
from app.schemas.text import limited

Alignment = Literal["aligned", "partly", "not_aligned"]
ResultText = Annotated[str, limited(500, min_length=1)]


class InterviewResult(BaseModel):
    """The very short summary that one of the two people reads."""

    alignment: Alignment
    summary: str


class InterviewOutcome(BaseModel):
    """The same judgement, written once for each reader."""

    alignment: Alignment
    founder_summary: ResultText
    candidate_summary: ResultText


class InterviewTurn(BaseModel):
    """What the model must return. Field order matters: it decides before it replies."""

    next_move: Literal["ask", "finish"]
    reply: Annotated[str, limited(2000, min_length=1)]
    result: InterviewOutcome | None


class Interview(BaseModel):
    connection_id: UUID
    is_open: bool
    founder_name: str
    candidate_name: str
    founder: dict[Topic, str]
    candidate: dict[Topic, str]
