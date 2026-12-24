import json

from app.schemas.agent import AgentTurn
from app.schemas.conversation import Message
from app.schemas.knowledge import Knowledge
from app.services.openai_service import OpenAIFailure, OpenAIService
from app.services.prompt import INSTRUCTIONS

MAX_ATTEMPTS = 2


async def next_turn(
    openai: OpenAIService, knowledge: Knowledge, messages: list[Message]
) -> AgentTurn:
    """Get the agent's next turn, giving it one chance to fix a turn that breaks the rules."""
    data = build_data_block(knowledge, messages)
    note = None
    for _ in range(MAX_ATTEMPTS):
        turn = await openai.generate(INSTRUCTIONS, data, AgentTurn, note)
        problem = find_problem(knowledge, turn)
        if problem is None:
            return turn
        note = f"Your previous attempt was rejected: {problem} Write a new turn."
    raise OpenAIFailure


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
    open_ids = {c.id for c in knowledge.contradictions if c.resolution is None}
    resolved_ids = {c.id for c in turn.resolved_contradictions}
    if not resolved_ids <= open_ids:
        return "you resolved a contradiction id that is not open."
    if turn.user_wants_to_stop:
        return None
    if turn.new_contradictions and turn.next_move != "challenge":
        return "you found a new contradiction, so next_move must be challenge."
    if turn.next_move != "finish":
        return None
    if open_ids - resolved_ids:
        return "you cannot finish while a contradiction is unresolved. Ask about it."
    understanding = {t.topic: t.understanding for t in [*knowledge.topics, *turn.updated_topics]}
    weak = [topic for topic, level in understanding.items() if level != "enough"]
    if weak:
        return f"you cannot finish while these topics are not enough: {', '.join(weak)}."
    return None
