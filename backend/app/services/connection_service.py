from uuid import UUID

import asyncpg

from app.errors import AppError
from app.models import (
    cofounder_model,
    connection_model,
    conversation_model,
    message_model,
    user_model,
)
from app.schemas.cofounder import Cofounders, Overview
from app.services.interview_prompt import INTERVIEW_OPENING
from app.services.wording import fill_name

MAX_CONNECTIONS = 50
UNKNOWN_PERSON = "We could not find this co-founder."
UNKNOWN_REQUEST = "We could not find this request."
CLOSED_REQUEST = "This request is no longer open."


async def load(pool: asyncpg.Pool, user_id: UUID) -> Cofounders:
    async with pool.acquire() as conn:
        return Cofounders(
            suggestions=await cofounder_model.list_suggestions(conn, user_id),
            connections=await connection_model.list_connections(conn, user_id, MAX_CONNECTIONS),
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
        await _require_both_free(conn, user_id, person_id)
        if not await connection_model.create(conn, user_id, person_id, suggestion):
            raise AppError(409, "You already have a request with this co-founder.")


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
            interview_id = await conversation_model.create_conversation(
                conn, user_id, connection_id
            )
            name = await user_model.get_name(conn, sender_id)
            opening = fill_name(INTERVIEW_OPENING, name)
            await message_model.add_message(conn, interview_id, "agent", opening)


async def decide(pool: asyncpg.Pool, user_id: UUID, connection_id: UUID, *, accept: bool) -> None:
    """After the interview, only the person who sent the request makes the final decision."""
    async with pool.acquire() as conn, conn.transaction():
        receiver_id = await connection_model.find_receiver(conn, connection_id, user_id)
        if receiver_id is None:
            raise AppError(404, UNKNOWN_REQUEST)
        await connection_model.lock_users(conn, user_id, receiver_id)
        status = "accepted" if accept else "rejected"
        if not await connection_model.change_status(conn, connection_id, "interviewed", status):
            raise AppError(409, CLOSED_REQUEST)
        if accept:
            # Everyone has one co-founder, so all their other requests end here.
            await connection_model.close_open(conn, user_id, receiver_id)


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


async def _require_both_free(conn: asyncpg.Connection, user_id: UUID, person_id: UUID) -> None:
    if await connection_model.has_cofounder(conn, user_id):
        raise AppError(409, "You already have a co-founder.")
    if await connection_model.has_cofounder(conn, person_id):
        raise AppError(409, "This co-founder is no longer free.")
