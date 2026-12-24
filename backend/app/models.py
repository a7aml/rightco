from enum import StrEnum
from typing import Annotated, Literal

from pydantic import AfterValidator, BaseModel, StringConstraints

MAX_MESSAGE_LENGTH = 4000


class Topic(StrEnum):
    STORY = "story"
    SKILLS = "skills_and_experience"
    PROJECT = "project_and_stage"
    STATED_NEED = "stated_need"
    REAL_NEED = "real_need"
    GOALS = "long_term_goals"
    TIME = "time_commitment"
    MONEY = "money_and_equity"
    WORKING_STYLE = "working_style"


Status = Literal["active", "stopped", "completed"]


def _limited(max_length: int, min_length: int = 0) -> AfterValidator:
    # Checked after parsing rather than in the JSON schema, because support for length
    # keywords in OpenAI's strict mode varies between models.
    def check(value: str | list[str]) -> str | list[str]:
        size = len(value.strip()) if isinstance(value, str) else len(value)
        if not min_length <= size <= max_length:
            raise ValueError(f"length must be between {min_length} and {max_length}")
        return value

    return AfterValidator(check)


ShortText = Annotated[str, _limited(1000)]
RequiredText = Annotated[str, _limited(1000, min_length=1)]
TextList = Annotated[list[ShortText], _limited(40)]


class TopicKnowledge(BaseModel):
    topic: Topic
    facts: TextList
    missing: TextList
    summary: ShortText
    understanding: Literal["none", "partial", "enough"]


class NewContradiction(BaseModel):
    first_statement: RequiredText
    second_statement: RequiredText


class ResolvedContradiction(BaseModel):
    id: int
    resolution: RequiredText


class Contradiction(NewContradiction):
    id: int
    resolution: str | None = None


class Knowledge(BaseModel):
    topics: list[TopicKnowledge]
    contradictions: list[Contradiction]


class AgentTurn(BaseModel):
    """What the model must return. Field order matters: it analyses before it replies."""

    updated_topics: list[TopicKnowledge]
    new_contradictions: list[NewContradiction]
    resolved_contradictions: list[ResolvedContradiction]
    user_wants_to_stop: bool
    next_move: Literal["dig_deeper", "challenge", "change_topic", "finish"]
    reply: Annotated[str, _limited(2000, min_length=1)]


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
