from uuid import UUID

import asyncpg

from app.schemas.conversation import Message


async def add_message(
    conn: asyncpg.Connection, conversation_id: UUID, role: str, content: str
) -> Message:
    row = await conn.fetchrow(
        """
        insert into messages (conversation_id, role, content) values ($1, $2, $3)
        returning id, role, content
        """,
        conversation_id,
        role,
        content,
    )
    return Message(**row)


async def list_messages(
    conn: asyncpg.Connection, conversation_id: UUID, limit: int, before: int | None = None
) -> list[Message]:
    """Return the latest messages, oldest first."""
    rows = await conn.fetch(
        """
        select id, role, content from messages
        where conversation_id = $1 and ($2::bigint is null or id < $2)
        order by id desc limit $3
        """,
        conversation_id,
        before,
        limit,
    )
    return [Message(**row) for row in reversed(rows)]
