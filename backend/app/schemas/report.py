from datetime import datetime
from typing import Annotated, Literal
from uuid import UUID

from pydantic import BaseModel

from app.schemas.text import user_text

Category = Literal["person", "safety", "ai", "privacy", "other"]
ReportStatus = Literal["received", "in_review", "solved"]


class NewReport(BaseModel):
    category: Category
    details: Annotated[str, user_text(4000)]
    person_id: UUID | None = None
    include_messages: bool = False


class Report(BaseModel):
    """What the person who wrote it sees."""

    id: int
    category: Category
    details: str
    # Nothing when the report is not about a person, or that account is gone.
    person_name: str | None
    status: ReportStatus
    answer: str
    created_at: datetime


class CopiedMessage(BaseModel):
    is_reporter: bool
    content: str
    created_at: datetime


class ReviewReport(Report):
    """What the human reviewer sees."""

    reporter_name: str
    messages: list[CopiedMessage]


class ReviewList(BaseModel):
    reports: list[ReviewReport]
    has_more: bool


class Review(BaseModel):
    status: ReportStatus
    answer: Annotated[str, user_text(2000)] | Literal[""]
