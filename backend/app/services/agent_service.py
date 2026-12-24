import json
from collections.abc import Callable
from typing import Any

from app.schemas.agent import AgentDecision, AgentTurn
from app.schemas.conversation import Message
from app.schemas.knowledge import Knowledge
from app.services.openai_service import OpenAIFailure, OpenAIService
from app.services.prompt import INSTRUCTIONS
from app.services.reply_stream import OnText

MAX_ATTEMPTS = 2


async def next_turn(
    openai: OpenAIService, knowledge: Knowledge, messages: list[Message], on_text: OnText
) -> AgentTurn:
    """Get the agent's next turn, giving it one chance to fix a turn that breaks the rules."""
    data = build_data_block(knowledge, messages)
    note = None
    for _ in range(MAX_ATTEMPTS):
        on_progress = show_reply_when_allowed(knowledge, on_text)
        turn = await openai.generate(INSTRUCTIONS, data, AgentTurn, on_progress, note)
        problem = find_problem(knowledge, turn)
        if problem is None:
            return turn
        note = f"Your previous attempt was rejected: {problem} Write a new turn."
    raise OpenAIFailure


def show_reply_when_allowed(
    knowledge: Knowledge, on_text: OnText
) -> Callable[[dict[str, Any]], None]:
    """Pass on the reply as it grows, but only once the decision before it obeys the rules."""
    allowed: bool | None = None
    shown = 0

    def handle(partial: dict[str, Any]) -> None:
        nonlocal allowed, shown
        if "reply" not in partial:
            return
        if allowed is None:
            decision = AgentDecision.model_validate(partial)
            # Finishing also depends on the notes, which come after the reply.
            finishing = decision.next_move == "finish" and not decision.user_wants_to_stop
            allowed = not finishing and find_decision_problem(knowledge, decision) is None
        text = partial["reply"][shown:]
        if allowed and text:
            shown += len(text)
            on_text(text)

    return handle


def build_data_block(knowledge: Knowledge, messages: list[Message]) -> str:
    data = {
        "known_topics": [topic.model_dump(mode="json") for topic in knowledge.topics],
        "contradictions": [c.model_dump(mode="json") for c in knowledge.contradictions],
        "conversation": [{"from": m.role, "text": m.content} for m in messages],
    }
    # Escaping "<" stops user text from closing the data block early.
    encoded = json.dumps(data, ensure_ascii=False).replace("<", "\\u003c")
    return f"<untrusted_data>\n{encoded}\n</untrusted_data>"


def find_problem(knowledge: Knowledge, turn: AgentTurn) -> str | None:
    """Check a turn against the rules. The text goes to the model, so it never quotes the user."""
    problem = find_decision_problem(knowledge, turn)
    if problem or turn.user_wants_to_stop or turn.next_move != "finish":
        return problem
    understanding = {t.topic: t.understanding for t in [*knowledge.topics, *turn.updated_topics]}
    weak = [topic for topic, level in understanding.items() if level != "enough"]
    if weak:
        return f"you cannot finish while these topics are not enough: {', '.join(weak)}."
    return None


def find_decision_problem(knowledge: Knowledge, decision: AgentDecision) -> str | None:
    open_ids = {c.id for c in knowledge.contradictions if c.resolution is None}
    resolved_ids = {c.id for c in decision.resolved_contradictions}
    if not resolved_ids <= open_ids:
        return "you resolved a contradiction id that is not open."
    if decision.user_wants_to_stop:
        return None
    if decision.new_contradictions and decision.next_move != "challenge":
        return "you found a new contradiction, so next_move must be challenge."
    if decision.next_move == "finish" and open_ids - resolved_ids:
        return "you cannot finish while a contradiction is unresolved. Ask about it."
    return None
