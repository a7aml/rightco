from typing import Annotated, Literal
from uuid import UUID

from pydantic import BaseModel

from app.schemas.interview import InterviewResult
from app.schemas.knowledge import Topic
from app.schemas.text import limited

ConnectionStatus = Literal[
    "pending", "interviewing", "interviewed", "accepted", "declined", "rejected", "closed"
]
MatchText = Annotated[str, limited(600, min_length=1)]


class Match(BaseModel):
    """One person the model picked. `number` is their place in the list it was given."""

    number: int
    reason: MatchText
    concern: MatchText
    introduction: MatchText


class MatchList(BaseModel):
    """What the model must return, best match first."""

    matches: list[Match]


class Candidate(BaseModel):
    id: UUID
    summaries: dict[Topic, str]


class Person(BaseModel):
    id: UUID
    name: str
    is_mock: bool


class Suggestion(BaseModel):
    person: Person
    reason: str
    concern: str
    introduction: str


class Connection(BaseModel):
    id: UUID
    person: Person
    sent_by_me: bool
    status: ConnectionStatus
    introduction: str
    # Nothing while they are changing their profile.
    project: str | None
    interview_id: UUID | None
    result: InterviewResult | None


class Cofounders(BaseModel):
    suggestions: list[Suggestion]
    connections: list[Connection]


class Overview(BaseModel):
    """What one person may see of another. Never contains an email address."""

    person: Person
    summaries: dict[Topic, str]


class ConnectRequest(BaseModel):
    person_id: UUID
