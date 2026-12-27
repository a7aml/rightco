from uuid import UUID

import asyncpg

from app.schemas.direct_message import DirectMessage


async def is_open(conn: asyncpg.Connection, connection_id: UUID, user_id: UUID) -> bool:
    """Only the two co-founders of an accepted connection can use its chat."""
    return await conn.fetchval(
        """
        select exists (
            select 1 from connections
            where id = $1 and $2 in (sender_id, receiver_id) and status = 'accepted'
        )
        """,
        connection_id,
        user_id,
    )


async def add_message(
    conn: asyncpg.Connection, connection_id: UUID, user_id: UUID, content: str
) -> DirectMessage:
    row = await conn.fetchrow(
        """
        insert into direct_messages (connection_id, sender_id, content) values ($1, $2, $3)
        returning id, true as is_mine, content
        """,
        connection_id,
        user_id,
        content,
    )
    return DirectMessage(**row)


async def list_messages(
    conn: asyncpg.Connection, connection_id: UUID, user_id: UUID, limit: int, before: int | None
) -> list[DirectMessage]:
    """Return the latest messages, oldest first."""
    rows = await conn.fetch(
        """
        select id, sender_id = $2 as is_mine, content from direct_messages
        where connection_id = $1 and ($3::bigint is null or id < $3)
        order by id desc limit $4
        """,
        connection_id,
        user_id,
        before,
        limit,
    )
    return [DirectMessage(**row) for row in reversed(rows)]
