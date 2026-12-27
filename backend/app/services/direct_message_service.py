from uuid import UUID

import asyncpg

from app.errors import AppError
from app.models import direct_message_model
from app.schemas.direct_message import DirectMessage, DirectMessages

PAGE_SIZE = 50


async def load(
    pool: asyncpg.Pool, connection_id: UUID, user_id: UUID, before: int | None
) -> DirectMessages:
    async with pool.acquire() as conn:
        await _require_cofounder(conn, connection_id, user_id)
        messages = await direct_message_model.list_messages(
            conn, connection_id, user_id, PAGE_SIZE + 1, before
        )
    return DirectMessages(messages=messages[-PAGE_SIZE:], has_more=len(messages) > PAGE_SIZE)


async def send(
    pool: asyncpg.Pool, connection_id: UUID, user_id: UUID, content: str
) -> DirectMessage:
    async with pool.acquire() as conn:
        await _require_cofounder(conn, connection_id, user_id)
        return await direct_message_model.add_message(conn, connection_id, user_id, content)


async def _require_cofounder(conn: asyncpg.Connection, connection_id: UUID, user_id: UUID) -> None:
    if not await direct_message_model.is_open(conn, connection_id, user_id):
        raise AppError(404, "We could not find this chat.")
