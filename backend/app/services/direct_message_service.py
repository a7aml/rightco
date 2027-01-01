from uuid import UUID

import asyncpg

from app.errors import AppError
from app.models import direct_message_model
from app.schemas.direct_message import DirectChat, DirectMessage, DirectMessages

PAGE_SIZE = 50
MAX_CHATS = 50


async def list_chats(pool: asyncpg.Pool, user_id: UUID) -> list[DirectChat]:
    async with pool.acquire() as conn:
        return await direct_message_model.list_chats(conn, user_id, MAX_CHATS)


async def load(
    pool: asyncpg.Pool, connection_id: UUID, user_id: UUID, before: int | None
) -> DirectMessages:
    async with pool.acquire() as conn:
        await _require_open_chat(conn, connection_id, user_id)
        messages = await direct_message_model.list_messages(
            conn, connection_id, user_id, PAGE_SIZE + 1, before
        )
    return DirectMessages(messages=messages[-PAGE_SIZE:], has_more=len(messages) > PAGE_SIZE)


async def send(
    pool: asyncpg.Pool, connection_id: UUID, user_id: UUID, content: str
) -> DirectMessage:
    async with pool.acquire() as conn:
        await _require_open_chat(conn, connection_id, user_id)
        return await direct_message_model.add_message(conn, connection_id, user_id, content)


async def mark_read(
    pool: asyncpg.Pool, connection_id: UUID, user_id: UUID, message_id: int
) -> None:
    async with pool.acquire() as conn:
        await _require_open_chat(conn, connection_id, user_id)
        await direct_message_model.mark_read(conn, connection_id, user_id, message_id)


async def _require_open_chat(conn: asyncpg.Connection, connection_id: UUID, user_id: UUID) -> None:
    if not await direct_message_model.is_open(conn, connection_id, user_id):
        raise AppError(404, "We could not find this chat.")
