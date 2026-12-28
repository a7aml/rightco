from typing import Annotated, Literal

from pydantic import BaseModel

from app.schemas.handover import Handover, is_urgent
from app.schemas.knowledge import NewContradiction, Topic, TopicKnowledge
from app.schemas.text import RequiredText, limited


class ResolvedContradiction(BaseModel):
    id: int
    resolution: RequiredText


class AgentDecision(BaseModel):
    handover: Handover
    new_contradictions: list[NewContradiction]
    resolved_contradictions: list[ResolvedContradiction]
    user_wants_to_stop: bool
    covered_topics: list[Topic]
    next_move: Literal["dig_deeper", "challenge", "change_topic", "explain", "finish"]
    asked_topic: Topic | None

    @property
    def is_urgent(self) -> bool:
        return is_urgent(self.handover)

    @property
    def counted_topic(self) -> Topic | None:
        """The topic that uses up a question. A new contradiction gets an extra one."""
        is_free = self.user_wants_to_stop or self.new_contradictions or self.next_move == "finish"
        return None if is_free else self.asked_topic


class AgentTurn(AgentDecision):
    """What the model must return. Field order matters: it decides, replies, then takes notes."""

    reply: Annotated[str, limited(2000, min_length=1)]
    updated_topics: list[TopicKnowledge]
