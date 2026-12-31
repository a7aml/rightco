from typing import Any

import asyncpg

from app.models import interview_model
from app.schemas.conversation import Message
from app.schemas.handover import is_urgent
from app.schemas.interview import Interview, InterviewTurn
from app.schemas.knowledge import Topic
from app.services.agent_service import MAX_ATTEMPTS, show_reply_when_allowed
from app.services.data_block import build_data_block
from app.services.interview_prompt import (
    INTERVIEW_INSTRUCTIONS,
    INTERVIEW_OPENING,
    MAX_INTERVIEW_QUESTIONS,
)
from app.services.openai_service import OpenAIFailure, OpenAIService
from app.services.reply_stream import Answer, OnText
from app.services.search_service import hide_private
from app.services.wording import fill_name, find_wording_problem, hide_name


async def answer(
    interview: Interview, openai: OpenAIService, messages: list[Message], on_text: OnText
) -> Answer:
    turn = await next_turn(openai, interview, messages, on_text)
    if turn.is_urgent or turn.next_move == "ask":
        return Answer(turn.reply, "active", handover=turn.handover)

    # Each summary is about the other person.
    outcome = turn.result.model_copy(
        update={
            "founder_summary": fill_name(turn.result.founder_summary, interview.candidate_name),
            "candidate_summary": fill_name(turn.result.candidate_summary, interview.founder_name),
        }
    )

    async def save(conn: asyncpg.Connection, _message_id: int) -> None:
        await interview_model.save_result(conn, interview.connection_id, outcome)

    return Answer(turn.reply, "completed", save, turn.handover)


async def next_turn(
    openai: OpenAIService, interview: Interview, messages: list[Message], on_text: OnText
) -> InterviewTurn:
    """Get the next question or the result, with one chance to fix a turn that breaks the rules."""
    # Every message from the agent is one question, because it never writes again after finishing.
    messages = leave_out_urgent(messages)
    questions_left = MAX_INTERVIEW_QUESTIONS - sum(m.role == "agent" for m in messages)
    opening = fill_name(INTERVIEW_OPENING, interview.founder_name)
    data = build_data_block(
        {
            "questions_left": max(questions_left, 0),
            # Neither person has shared their saved money details with the other yet.
            "founder": describe_profile(interview.founder, interview.founder_name),
            "candidate": describe_profile(interview.candidate, interview.candidate_name),
            "interview": [
                {
                    "from": "candidate" if m.role == "user" else "agent",
                    # The model never learns names, so it gets the opening without one.
                    "text": INTERVIEW_OPENING if m.content == opening else m.content,
                }
                for m in messages
            ],
        }
    )

    def is_allowed(partial_turn: dict[str, Any]) -> bool:
        # Finishing also depends on the result, which comes after the reply.
        asks = partial_turn["next_move"] == "ask" and questions_left > 0
        return asks or is_urgent(partial_turn["handover"])

    note = None
    for _ in range(MAX_ATTEMPTS):
        on_progress = show_reply_when_allowed(is_allowed, on_text)
        turn = await openai.generate(INTERVIEW_INSTRUCTIONS, data, InterviewTurn, on_progress, note)
        problem = find_problem(turn, questions_left)
        if problem is None:
            return turn
        note = f"Your previous attempt was rejected: {problem} Write a new turn."
    raise OpenAIFailure


def describe_profile(summaries: dict[Topic, str], name: str) -> dict[Topic, str]:
    return {topic: hide_name(text, name) for topic, text in hide_private(summaries).items()}


def leave_out_urgent(messages: list[Message]) -> list[Message]:
    """Someone else reads the summary, so words about distress or danger never reach its writer."""
    urgent = {i for i, message in enumerate(messages) if is_urgent(message.handover)}
    return [m for i, m in enumerate(messages) if i not in urgent and i + 1 not in urgent]


def find_problem(turn: InterviewTurn, questions_left: int) -> str | None:
    if turn.is_urgent:
        return None
    if turn.next_move == "ask":
        return None if questions_left > 0 else "you have no questions left, so finish."
    if turn.result is None:
        return "you finished without a result."
    return find_wording_problem(turn.result.founder_summary, turn.result.candidate_summary)
