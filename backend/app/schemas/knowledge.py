from enum import StrEnum
from typing import Literal

from pydantic import BaseModel

from app.schemas.text import RequiredText, ShortText, TextList

Understanding = Literal["none", "partial", "enough"]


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


class TopicKnowledge(BaseModel):
    topic: Topic
    facts: TextList
    missing: TextList
    summary: ShortText
    understanding: Understanding


class KnownTopic(TopicKnowledge):
    questions_asked: int = 0


class NewContradiction(BaseModel):
    first_statement: RequiredText
    second_statement: RequiredText


class Contradiction(NewContradiction):
    id: int
    resolution: str | None = None


class Knowledge(BaseModel):
    topics: list[KnownTopic]
    contradictions: list[Contradiction]
