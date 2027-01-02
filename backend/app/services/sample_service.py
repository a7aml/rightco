from uuid import UUID

import asyncpg

from app.config import get_settings
from app.errors import AppError
from app.models import connection_model, conversation_model, interview_model, message_model
from app.schemas.interview import Interview, SampleInterview, SampleTurn
from app.services.agent_service import MAX_ATTEMPTS
from app.services.connection_service import CLOSED_REQUEST, UNKNOWN_REQUEST, open_interview
from app.services.data_block import build_data_block
from app.services.interview_prompt import MAX_INTERVIEW_QUESTIONS
from app.services.interview_service import (
    describe_seeker,
    describe_unknown,
    first_question_of,
    save_outcome,
)
from app.services.openai_service import OpenAIFailure, OpenAIService
from app.services.sample_prompt import SAMPLE_INSTRUCTIONS
from app.services.wording import (
    ANY_FOUNDER,
    NAME,
    OTHER,
    SEEKER,
    fill_name,
    find_amount_problem,
    find_summary_problem,
    hide_identity,
)

# Every question, every answer and the goodbye.
MAX_MESSAGES = 2 * MAX_INTERVIEW_QUESTIONS + 1
THANKS = "Thank you, that was very clear. You will both get a short summary now."


async def answer(
    pool: asyncpg.Pool, openai: OpenAIService, user_id: UUID, connection_id: UUID
) -> None:
    """Agree, answer and say yes for a Sample person, because nobody is there to click.

    This is the only approval without a real click. It never works for a real person.
    """
    sample_id, interview_id, interview = await _claim(pool, user_id, connection_id)
    try:
        written = await _write(openai, interview)
        async with pool.acquire() as conn, conn.transaction():
            await message_model.add_message(conn, interview_id, "user", written.first_answer)
            for turn in written.more:
                await message_model.add_message(conn, interview_id, "agent", turn.question)
                await message_model.add_message(conn, interview_id, "user", turn.answer)
            await message_model.add_reply(conn, interview_id, THANKS, "completed", "none")
            await save_outcome(conn, interview, written.result)
            await connection_model.say_yes(conn, connection_id, sample_id)
    except BaseException as error:
        # Also covers cancelled requests, so the user can always try again straight away.
        async with pool.acquire() as conn:
            await conversation_model.release_reply(conn, interview_id)
        if isinstance(error, OpenAIFailure):
            raise AppError(503, "The Sample person could not answer. Please try again.") from error
        raise


async def load_interview(
    pool: asyncpg.Pool, user_id: UUID, connection_id: UUID
) -> list[SampleTurn]:
    """What the agent asked a Sample person. The answers of a real person stay private."""
    async with pool.acquire() as conn:
        if await connection_model.find_sample_receiver(conn, connection_id, user_id) is None:
            raise AppError(404, UNKNOWN_REQUEST)
        interview_id = await interview_model.find_finished(conn, connection_id)
        if interview_id is None:
            return []
        interview = await interview_model.get_interview(conn, interview_id)
        messages = await message_model.list_messages(conn, interview_id, MAX_MESSAGES)
    # The opening also holds an introduction that was written for the Sample person.
    questions = [first_question_of(interview), *[m.content for m in messages[2::2]]]
    answers = [m.content for m in messages[1::2]]
    # The last message only says thank you, so it has no answer.
    return [
        SampleTurn(question=fill_name(question, ANY_FOUNDER), answer=fill_name(text, ANY_FOUNDER))
        for question, text in zip(questions, answers, strict=False)
    ]


async def _claim(
    pool: asyncpg.Pool, user_id: UUID, connection_id: UUID
) -> tuple[UUID, UUID, Interview]:
    """Accept the request and reserve the answer, so two clicks are never paid for twice."""
    async with pool.acquire() as conn, conn.transaction():
        sample_id = await connection_model.find_sample_receiver(conn, connection_id, user_id)
        if sample_id is None or not get_settings().sample_people_answer:
            raise AppError(404, UNKNOWN_REQUEST)
        await connection_model.lock_users(conn, user_id, sample_id)
        if await connection_model.change_status(conn, connection_id, "pending", "interviewing"):
            interview_id = await open_interview(conn, sample_id, connection_id)
        else:
            interview_id = await interview_model.find_open(conn, connection_id)
        if interview_id is None:
            raise AppError(409, CLOSED_REQUEST)
        if not await conversation_model.claim_reply(conn, interview_id):
            raise AppError(409, "The Sample person is still answering.")
        return sample_id, interview_id, await interview_model.get_interview(conn, interview_id)


async def _write(openai: OpenAIService, interview: Interview) -> SampleInterview:
    """One call writes the whole interview, which costs far less than one call per question."""
    data = build_data_block(
        {
            "still_unknown": describe_unknown(interview),
            # It was written for the candidate, so the name in it is the founder's.
            "first_question": first_question_of(interview).replace(NAME, SEEKER),
            "SEEKER PROFILE": describe_seeker(interview),
            # The money details of a Sample person are invented, so the answers can use them.
            "OTHER PROFILE": {
                **{
                    topic: hide_identity(text, interview.candidate_name, OTHER)
                    for topic, text in interview.candidate.items()
                },
                "experience": interview.candidate_experience,
            },
        }
    )
    note = None
    for _ in range(MAX_ATTEMPTS):
        written = await openai.generate(
            SAMPLE_INSTRUCTIONS, data, SampleInterview, lambda _: None, note
        )
        problem = _find_problem(written)
        if problem is None:
            return written
        note = f"Your previous attempt was rejected: {problem} Write it again."
    raise OpenAIFailure


def _find_problem(written: SampleInterview) -> str | None:
    if not 1 <= len(written.more) < MAX_INTERVIEW_QUESTIONS:
        return f"write one to {MAX_INTERVIEW_QUESTIONS - 1} more questions."
    answers = [
        written.first_answer,
        *[text for t in written.more for text in (t.question, t.answer)],
    ]
    if any(SEEKER in text or OTHER in text for text in answers):
        return f"{SEEKER} and {OTHER} belong only in the summary."
    return find_summary_problem(written.result.summary) or find_amount_problem(*answers)
