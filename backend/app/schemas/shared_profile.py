from typing import Annotated

from pydantic import BaseModel

from app.schemas.knowledge import Topic
from app.schemas.text import limited


class SharedText(BaseModel):
    topic: Topic
    text: Annotated[str, limited(1200, min_length=1)]


class SharedTexts(BaseModel):
    """What the model must return: one text for each topic it was given."""

    texts: list[SharedText]


class SharedProfile(BaseModel):
    """A confirmed profile as other people read it. Money is only for a co-founder."""

    summaries: dict[Topic, str]
    money_summary: str
