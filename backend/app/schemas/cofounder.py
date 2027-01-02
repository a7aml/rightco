from typing import Annotated, Literal
from uuid import UUID

from pydantic import BaseModel

from app.schemas.interview import InterviewResult
from app.schemas.knowledge import Topic
from app.schemas.text import limited

ConnectionStatus = Literal[
    "pending", "interviewing", "interviewed", "accepted", "declined", "rejected", "closed", "ended"
]
MatchText = Annotated[str, limited(600, min_length=1)]

BringsText = Annotated[str, limited(200, min_length=1)]


class Match(BaseModel):
    """One person the model picked. `number` is their place in the list it was given."""

    number: int
    reason: MatchText
    concern: MatchText
    # The first interview question, which asks the person about the concern.
    question: MatchText
    introduction: MatchText
    user_brings: BringsText
    person_brings: BringsText


class MatchList(BaseModel):
    """What the model must return, best match first."""

    matches: list[Match]


class Unknown(BaseModel):
    """What no profile answers, and the question that asks for it."""

    concern: MatchText
    question: MatchText


class UnknownCheck(BaseModel):
    """What the model must return. It looks for the line first, and then decides."""

    line: str | None
    answer: Literal["YES", "NO"]
    replacement: Unknown | None


class Candidate(BaseModel):
    id: UUID
    name: str
    experience: str | None
    summaries: dict[Topic, str]


class Person(BaseModel):
    id: UUID
    # A letter such as "Person A", never the real name.
    name: str
    is_mock: bool
    # Where a Sample person worked, and whether this is a first project.
    experience: str | None


class Suggestion(BaseModel):
    person: Person
    reason: str
    concern: str
    introduction: str
    # Nothing in suggestions from before both sides had a text.
    user_brings: str | None
    person_brings: str | None


class Connection(BaseModel):
    id: UUID
    person: Person
    sent_by_me: bool
    status: ConnectionStatus
    introduction: str
    user_brings: str | None
    person_brings: str | None
    # From the last confirmed profile, or nothing when there is no shared copy yet.
    project: str | None
    is_updating: bool
    interview_id: UUID | None
    result: InterviewResult | None
    i_said_yes: bool
    # A Sample person, for whom the app answers.
    answers_itself: bool


class Cofounders(BaseModel):
    suggestions: list[Suggestion]
    connections: list[Connection]


class Overview(BaseModel):
    """What one person may see of another. Never contains a name, an email address or Money."""

    person: Person
    # The person has changed something since the last confirmation.
    is_updating: bool
    summaries: dict[Topic, str]


class ConnectRequest(BaseModel):
    person_id: UUID
