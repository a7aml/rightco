from uuid import UUID

import asyncpg

from app.config import get_settings
from app.errors import AppError
from app.models import (
    cofounder_model,
    connection_model,
    conversation_model,
    interview_model,
    label_model,
    message_model,
    user_model,
)
from app.schemas.cofounder import Cofounders, Overview
from app.services import demo_service
from app.services.interview_service import write_opening

MAX_CONNECTIONS = 50
UNKNOWN_PERSON = "We could not find this co-founder."
UNKNOWN_REQUEST = "We could not find this request."
CLOSED_REQUEST = "This request is no longer open."


async def load(pool: asyncpg.Pool, user_id: UUID) -> Cofounders:
    async with pool.acquire() as conn:
        return Cofounders(
            suggestions=await cofounder_model.list_suggestions(conn, user_id),
            connections=await connection_model.list_connections(
                conn, user_id, MAX_CONNECTIONS, get_settings().sample_people_answer
            ),
        )


async def load_overview(pool: asyncpg.Pool, viewer_id: UUID, person_id: UUID) -> Overview:
    async with pool.acquire() as conn:
        overview = await cofounder_model.get_overview(conn, viewer_id, person_id)
    if overview is None:
        raise AppError(404, UNKNOWN_PERSON)
    return overview


async def connect(pool: asyncpg.Pool, user_id: UUID, person_id: UUID) -> None:
    """Send the introduction the user has just read to someone who was suggested to them."""
    async with pool.acquire() as conn, conn.transaction():
        await connection_model.lock_users(conn, user_id, person_id)
        suggestion = await cofounder_model.find_suggestion(conn, user_id, person_id)
        if suggestion is None:
            raise AppError(404, UNKNOWN_PERSON)
        if await cofounder_model.get_confirmed_summaries(conn, user_id) is None:
            raise AppError(409, "Please confirm your profile first.")
        if not await connection_model.create(conn, user_id, person_id, suggestion):
            raise AppError(409, "You already have a request with this co-founder.")
        await label_model.assign(conn, person_id, [user_id])


async def answer_request(
    pool: asyncpg.Pool, user_id: UUID, connection_id: UUID, *, accept: bool
) -> None:
    """Only the person who received a request can answer it. Accepting starts the interview."""
    async with pool.acquire() as conn, conn.transaction():
        sender_id = await connection_model.find_sender(conn, connection_id, user_id)
        if sender_id is None:
            raise AppError(404, UNKNOWN_REQUEST)
        await connection_model.lock_users(conn, user_id, sender_id)
        status = "interviewing" if accept else "declined"
        if not await connection_model.change_status(conn, connection_id, "pending", status):
            raise AppError(409, CLOSED_REQUEST)
        if accept:
            await open_interview(conn, user_id, connection_id)


async def open_interview(conn: asyncpg.Connection, receiver_id: UUID, connection_id: UUID) -> UUID:
    """Start the interview with a question about what is still unknown."""
    interview_id = await conversation_model.create_conversation(conn, receiver_id, connection_id)
    interview = await interview_model.get_interview(conn, interview_id)
    await message_model.add_message(conn, interview_id, "agent", write_opening(interview))
    return interview_id


async def decide(pool: asyncpg.Pool, user_id: UUID, connection_id: UUID, *, accept: bool) -> None:
    """After the interview, the chat needs a yes from both people. One no keeps it closed."""
    async with pool.acquire() as conn, conn.transaction():
        other_id = await connection_model.find_other(conn, connection_id, user_id)
        if other_id is None:
            raise AppError(404, UNKNOWN_REQUEST)
        await connection_model.lock_users(conn, user_id, other_id)
        if accept:
            saved = await connection_model.say_yes(conn, connection_id, user_id)
            # Nobody is there to click for a Sample person who sent the request.
            if get_settings().sample_people_answer and await user_model.is_mock(conn, other_id):
                await connection_model.say_yes(conn, connection_id, other_id)
                if saved:
                    await demo_service.say_hello(conn, connection_id, user_id, other_id)
        else:
            saved = await connection_model.change_status(
                conn, connection_id, "interviewed", "rejected"
            )
        if not saved:
            raise AppError(409, CLOSED_REQUEST)


async def end(pool: asyncpg.Pool, user_id: UUID, connection_id: UUID) -> None:
    """Either person can leave. The row stays, so these two are never brought together again."""
    async with pool.acquire() as conn, conn.transaction():
        other_id = await connection_model.find_other(conn, connection_id, user_id)
        if other_id is None:
            raise AppError(404, UNKNOWN_REQUEST)
        await connection_model.lock_users(conn, user_id, other_id)
        if not await connection_model.end(conn, connection_id):
            raise AppError(409, "This connection has already ended.")
        await cofounder_model.forget_suggestions(conn, user_id, other_id)
