from typing import Any

import asyncpg

from app.models import interview_model
from app.schemas.conversation import Message
from app.schemas.handover import is_urgent
from app.schemas.interview import Interview, InterviewOutcome, InterviewTurn
from app.services.agent_service import MAX_ATTEMPTS, show_reply_when_allowed
from app.services.data_block import build_data_block
from app.services.interview_prompt import (
    GENERAL_QUESTION,
    INTERVIEW_INSTRUCTIONS,
    INTERVIEW_OPENING,
    MAX_INTERVIEW_QUESTIONS,
)
from app.services.openai_service import OpenAIFailure, OpenAIService
from app.services.reply_stream import Answer, OnText
from app.services.search_service import describe
from app.services.wording import (
    NAME,
    OTHER,
    SEEKER,
    fill_name,
    find_summary_problem,
    hide_identity,
)


async def answer(
    interview: Interview, openai: OpenAIService, messages: list[Message], on_text: OnText
) -> Answer:
    turn = await next_turn(openai, interview, messages, on_text)
    if turn.is_urgent or turn.next_move == "ask":
        return Answer(turn.reply, "active", handover=turn.handover, asked_topic=turn.asked_topic)

    async def save(conn: asyncpg.Connection, _message_id: int) -> None:
        await save_outcome(conn, interview, turn.result)

    return Answer(turn.reply, "completed", save, turn.handover)


async def save_outcome(
    conn: asyncpg.Connection, interview: Interview, outcome: InterviewOutcome
) -> None:
    """Each person reads their own first name. The founder reads a letter for the other person."""
    summary = outcome.summary
    for_founder = fill_name(summary, NAME, OTHER)
    for_founder = fill_name(for_founder, _first_name(interview.founder_name), SEEKER)
    for_candidate = fill_name(summary, "the founder", SEEKER)
    for_candidate = fill_name(for_candidate, _first_name(interview.candidate_name), OTHER)
    await interview_model.save_result(
        conn, interview.connection_id, outcome.alignment, for_founder, for_candidate
    )


def _first_name(name: str) -> str:
    return name.split()[0]


async def next_turn(
    openai: OpenAIService, interview: Interview, messages: list[Message], on_text: OnText
) -> InterviewTurn:
    """Get the next question or the result, with one chance to fix a turn that breaks the rules."""
    # Every message from the agent is one question, because it never writes again after finishing.
    messages = leave_out_urgent(messages)
    questions_left = MAX_INTERVIEW_QUESTIONS - sum(m.role == "agent" for m in messages)
    data = build_data_block(
        {
            "questions_left": max(questions_left, 0),
            "still_unknown": describe_unknown(interview),
            # Neither person ever shares their saved money details with the other.
            "SEEKER PROFILE": describe_seeker(interview),
            "OTHER PROFILE": describe(
                interview.candidate,
                interview.candidate_name,
                interview.candidate_experience,
                OTHER,
            ),
            "OTHER ANSWERS": [
                {
                    "from": "candidate" if m.role == "user" else "agent",
                    "text": _hide_people(m.content, interview),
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


def describe_seeker(interview: Interview) -> dict[str, str]:
    return describe(interview.founder, interview.founder_name, label=SEEKER)


def describe_unknown(interview: Interview) -> str | None:
    """It was written for the founder, so the name in it is the candidate's."""
    return interview.still_unknown and interview.still_unknown.replace(NAME, OTHER)


def _hide_people(text: str, interview: Interview) -> str:
    """Both people read the summary, so its writer never learns a name or a phone number."""
    text = text.replace(interview.founder_label, SEEKER)
    return hide_identity(
        hide_identity(text, interview.founder_name, SEEKER), interview.candidate_name, OTHER
    )


def first_question_of(interview: Interview) -> str:
    return interview.first_question or GENERAL_QUESTION


def write_opening(interview: Interview) -> str:
    text = f"{INTERVIEW_OPENING}\n\n{first_question_of(interview)}"
    return fill_name(text, interview.founder_label)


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
    return find_summary_problem(turn.result.summary)
