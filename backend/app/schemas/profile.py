from typing import Annotated

from pydantic import BaseModel

from app.schemas.conversation import Status
from app.schemas.knowledge import Topic, Understanding
from app.schemas.text import user_text

MAX_SUMMARY_LENGTH = 1000


class ProfileTopic(BaseModel):
    topic: Topic
    understanding: Understanding
    summary: str


class Profile(BaseModel):
    """What the user may see. Facts, gaps and contradictions stay on the server."""

    status: Status
    confirmed: bool
    topics: list[ProfileTopic]


class SummaryEdit(BaseModel):
    summary: Annotated[str, user_text(MAX_SUMMARY_LENGTH)]
