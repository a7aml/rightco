from typing import Annotated, Literal
from uuid import UUID

from pydantic import BaseModel

from app.schemas.handover import Handover, is_urgent
from app.schemas.knowledge import Topic
from app.schemas.text import RequiredText, limited

Alignment = Literal["aligned", "partly", "not_aligned"]
ResultText = Annotated[str, limited(500, min_length=1)]


class InterviewResult(BaseModel):
    """The very short summary that one of the two people reads."""

    alignment: Alignment
    summary: str


class InterviewOutcome(BaseModel):
    """One judgement, in which SEEKER and OTHER stand for the two people."""

    alignment: Alignment
    summary: ResultText


class SampleTurn(BaseModel):
    question: RequiredText
    answer: RequiredText


class SampleInterview(BaseModel):
    """A whole interview with a Sample person, written by the model in one call."""

    first_answer: RequiredText
    more: list[SampleTurn]
    result: InterviewOutcome


class InterviewTurn(BaseModel):
    """What the model must return. Field order matters: it decides before it replies."""

    handover: Handover
    next_move: Literal["ask", "finish"]
    asked_topic: Topic | None
    reply: Annotated[str, limited(2000, min_length=1)]
    result: InterviewOutcome | None

    @property
    def is_urgent(self) -> bool:
        return is_urgent(self.handover)


class Interview(BaseModel):
    connection_id: UUID
    is_open: bool
    # The real names are only used to remove them from texts.
    founder_name: str
    candidate_name: str
    candidate_experience: str | None
    # What the candidate calls the founder.
    founder_label: str
    still_unknown: str | None
    first_question: str | None
    founder: dict[Topic, str]
    candidate: dict[Topic, str]
