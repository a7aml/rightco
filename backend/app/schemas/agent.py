from typing import Annotated, Literal

from pydantic import BaseModel

from app.schemas.knowledge import NewContradiction, TopicKnowledge
from app.schemas.text import RequiredText, limited


class ResolvedContradiction(BaseModel):
    id: int
    resolution: RequiredText


class AgentDecision(BaseModel):
    new_contradictions: list[NewContradiction]
    resolved_contradictions: list[ResolvedContradiction]
    user_wants_to_stop: bool
    next_move: Literal["dig_deeper", "challenge", "change_topic", "finish"]


class AgentTurn(AgentDecision):
    """What the model must return. Field order matters: it decides, replies, then takes notes."""

    reply: Annotated[str, limited(2000, min_length=1)]
    updated_topics: list[TopicKnowledge]
