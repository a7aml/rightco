from collections.abc import Callable
from functools import partial
from typing import Any

from app.schemas.agent import AgentDecision, AgentTurn
from app.schemas.conversation import Message
from app.schemas.knowledge import Knowledge, Topic
from app.services.data_block import build_data_block
from app.services.openai_service import OpenAIFailure, OpenAIService
from app.services.prompt import DEMO_INSTRUCTIONS, INSTRUCTIONS, MAX_DEMO_QUESTIONS
from app.services.reply_stream import OnText

MAX_ATTEMPTS = 2
MAX_QUESTIONS = 2


async def next_turn(
    openai: OpenAIService,
    knowledge: Knowledge,
    messages: list[Message],
    on_text: OnText,
    is_demo: bool = False,
) -> AgentTurn:
    """Get the agent's next turn, giving it one chance to fix a turn that breaks the rules."""
    questions_left = count_demo_questions_left(messages) if is_demo else None
    instructions = DEMO_INSTRUCTIONS if is_demo else INSTRUCTIONS
    data = describe_conversation(knowledge, messages, questions_left)
    is_allowed = partial(_can_show_reply, knowledge, questions_left)
    note = None
    for _ in range(MAX_ATTEMPTS):
        on_progress = show_reply_when_allowed(is_allowed, on_text)
        turn = await openai.generate(instructions, data, AgentTurn, on_progress, note)
        problem = find_problem(knowledge, turn, questions_left)
        if problem is None:
            return turn
        note = f"Your previous attempt was rejected: {problem} Write a new turn."
    raise OpenAIFailure


def count_demo_questions_left(messages: list[Message]) -> int:
    """The greeting is not counted, because the first message answers it."""
    asked = sum(message.role == "agent" for message in messages) - 1
    return max(MAX_DEMO_QUESTIONS - asked, 0)


def show_reply_when_allowed(
    is_allowed: Callable[[dict[str, Any]], bool], on_text: OnText
) -> Callable[[dict[str, Any]], None]:
    """Pass on the reply as it grows, but only once the decision before it obeys the rules."""
    allowed: bool | None = None
    shown = 0

    def handle(turn: dict[str, Any]) -> None:
        nonlocal allowed, shown
        if "reply" not in turn:
            return
        if allowed is None:
            allowed = is_allowed(turn)
        text = turn["reply"][shown:]
        if allowed and text:
            shown += len(text)
            on_text(text)

    return handle


def _can_show_reply(knowledge: Knowledge, questions_left: int | None, turn: dict[str, Any]) -> bool:
    decision = AgentDecision.model_validate(turn)
    # Finishing also depends on the notes, which come after the reply.
    finishing = decision.next_move == "finish" and not decision.user_wants_to_stop
    return decision.is_urgent or (
        not finishing and find_decision_problem(knowledge, decision, questions_left) is None
    )


def describe_conversation(
    knowledge: Knowledge, messages: list[Message], questions_left: int | None = None
) -> str:
    limit = {} if questions_left is None else {"questions_left": questions_left}
    return build_data_block(
        {
            **limit,
            "known_topics": [topic.model_dump(mode="json") for topic in knowledge.topics],
            "contradictions": [c.model_dump(mode="json") for c in knowledge.contradictions],
            "conversation": [{"from": m.role, "text": m.content} for m in messages],
        }
    )


def find_problem(
    knowledge: Knowledge, turn: AgentTurn, questions_left: int | None = None
) -> str | None:
    """Check a turn against the rules. The text goes to the model, so it never quotes the user."""
    if turn.is_urgent:
        # The person comes first, and nothing from this turn is learned.
        return None
    problem = find_decision_problem(knowledge, turn, questions_left)
    if problem or turn.user_wants_to_stop or turn.next_move != "finish":
        return problem
    understanding = {t.topic: t.understanding for t in [*knowledge.topics, *turn.updated_topics]}
    askable = find_askable(knowledge)
    weak = [topic for topic, level in understanding.items() if level != "enough"]
    weak = [topic for topic in weak if topic in askable]
    if weak and questions_left != 0:
        return f"you cannot finish yet. You can still ask about: {', '.join(weak)}."
    if understanding.get(Topic.REAL_NEED) == "none":
        return "you cannot finish before you conclude real_need from what you know."
    return None


def find_decision_problem(
    knowledge: Knowledge, decision: AgentDecision, questions_left: int | None = None
) -> str | None:
    open_ids = {c.id for c in knowledge.contradictions if c.resolution is None}
    resolved_ids = {c.id for c in decision.resolved_contradictions}
    if not resolved_ids <= open_ids:
        return "you resolved a contradiction id that is not open."
    if decision.user_wants_to_stop:
        return None
    if questions_left == 0:
        if decision.next_move == "finish" and not decision.new_contradictions:
            return None
        return "you have no questions left, so finish without a new contradiction."
    if decision.new_contradictions and decision.next_move != "challenge":
        return "you found a new contradiction, so next_move must be challenge."
    if decision.next_move == "finish" and open_ids - resolved_ids:
        return (
            "you cannot finish while a contradiction is unresolved. Resolve it from their answer."
        )
    if decision.new_contradictions or decision.next_move == "finish":
        return None
    return find_question_problem(knowledge, decision)


def find_question_problem(knowledge: Knowledge, decision: AgentDecision) -> str | None:
    """Every topic gets a first question before any topic gets its second and last one."""
    askable = find_askable(knowledge)
    if decision.asked_topic not in askable:
        options = ", ".join(askable) or "none, so finish"
        return f"asked_topic has no questions left. Topics you can still ask about: {options}."
    known = {t.topic: t for t in knowledge.topics}
    waiting = [
        topic
        for topic in askable
        if topic in known
        and known[topic].questions_asked == 0
        and known[topic].understanding != "enough"
        and topic not in decision.covered_topics
    ]
    is_first = decision.asked_topic not in known or not known[decision.asked_topic].questions_asked
    if waiting and not is_first and decision.next_move != "explain":
        return f"first ask one question about each of these topics: {', '.join(waiting)}."
    return None


def find_askable(knowledge: Knowledge) -> list[Topic]:
    """The real need is the agent's own conclusion, so it is never asked about."""
    used_up = {t.topic for t in knowledge.topics if t.questions_asked >= MAX_QUESTIONS}
    return [topic for topic in Topic if topic != Topic.REAL_NEED and topic not in used_up]
