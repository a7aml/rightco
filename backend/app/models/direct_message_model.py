import json
from uuid import UUID

import asyncpg

from app.models.cofounder_model import PERSON
from app.schemas.direct_message import DirectChat, DirectMessage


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
        returning id, true as is_mine, content, created_at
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
        select id, sender_id = $2 as is_mine, content, created_at from direct_messages
        where connection_id = $1 and ($3::bigint is null or id < $3)
        order by id desc limit $4
        """,
        connection_id,
        user_id,
        before,
        limit,
    )
    return [DirectMessage(**row) for row in reversed(rows)]


async def list_chats(conn: asyncpg.Connection, user_id: UUID, limit: int) -> list[DirectChat]:
    """The chats of this user's accepted connections, the latest message first."""
    rows = await conn.fetch(
        f"""
        select c.id as connection_id, {PERSON} as person, m.last_message, (
            select count(*) from direct_messages
            where connection_id = c.id and sender_id <> $1 and id > case
                when c.sender_id = $1 then c.sender_read_id else c.receiver_read_id end
        ) as unread
        from connections c
        join users u on u.id = case when c.sender_id = $1 then c.receiver_id else c.sender_id end
        left join lateral (
            select id, json_build_object(
                'id', id, 'is_mine', sender_id = $1, 'content', content, 'created_at', created_at
            ) as last_message
            from direct_messages where connection_id = c.id order by id desc limit 1
        ) m on true
        where $1 in (c.sender_id, c.receiver_id) and c.status = 'accepted'
        order by m.id desc nulls last, c.created_at desc limit $2
        """,
        user_id,
        limit,
    )
    return [
        DirectChat(
            **{
                **row,
                "person": json.loads(row["person"]),
                "last_message": json.loads(row["last_message"]) if row["last_message"] else None,
            }
        )
        for row in rows
    ]


async def mark_read(
    conn: asyncpg.Connection, connection_id: UUID, user_id: UUID, message_id: int
) -> None:
    """Never moves back, so a slow request cannot make a message unread again."""
    await conn.execute(
        """
        update connections set
            sender_read_id = case when sender_id = $2
                then greatest(sender_read_id, $3) else sender_read_id end,
            receiver_read_id = case when receiver_id = $2
                then greatest(receiver_read_id, $3) else receiver_read_id end
        where id = $1
        """,
        connection_id,
        user_id,
        message_id,
    )
