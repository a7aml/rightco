from uuid import UUID

import asyncpg

from app.schemas.conversation import ChatSummary, Status

# Longer than the slowest possible reply, so a crashed request cannot block a conversation forever.
STALE_REPLY_SECONDS = 180


async def create_conversation(
    conn: asyncpg.Connection, user_id: UUID, connection_id: UUID | None = None
) -> UUID:
    """With a connection, the conversation is an interview about it."""
    return await conn.fetchval(
        "insert into conversations (user_id, connection_id) values ($1, $2) returning id",
        user_id,
        connection_id,
    )


async def find_latest(conn: asyncpg.Connection, user_id: UUID) -> UUID | None:
    """The latest conversation about the user's own profile."""
    return await conn.fetchval(
        """
        select id from conversations where user_id = $1 and connection_id is null
        order by created_at desc limit 1
        """,
        user_id,
    )


async def list_chats(
    conn: asyncpg.Connection, user_id: UUID, limit: int, before: UUID | None
) -> list[ChatSummary]:
    """The user's profile chats, newest first. Interviews belong to their connection."""
    rows = await conn.fetch(
        """
        select c.id::text, c.created_at, (
            select left(content, 80) from messages
            where conversation_id = c.id and role = 'user' order by id limit 1
        ) as title
        from conversations c
        where c.user_id = $1 and c.connection_id is null and (
            $2::uuid is null
            or c.created_at < (select created_at from conversations where id = $2 and user_id = $1)
        )
        order by c.created_at desc limit $3
        """,
        user_id,
        before,
        limit,
    )
    return [ChatSummary(**row) for row in rows]


async def is_closed(conn: asyncpg.Connection, conversation_id: UUID) -> bool:
    """A finished interview, or a profile chat that a newer one has replaced."""
    return await conn.fetchval(
        """
        select case when connection_id is not null then status = 'completed' else exists (
            select 1 from conversations newer
            where newer.user_id = c.user_id and newer.connection_id is null
                and newer.created_at > c.created_at
        ) end
        from conversations c where id = $1
        """,
        conversation_id,
    )


async def is_answering(conn: asyncpg.Connection, conversation_id: UUID) -> bool:
    return await conn.fetchval(
        """
        select coalesce(reply_started_at >= now() - make_interval(secs => $2), false)
        from conversations where id = $1
        """,
        conversation_id,
        float(STALE_REPLY_SECONDS),
    )


async def get_status(
    conn: asyncpg.Connection, conversation_id: UUID, user_id: UUID, lock: bool = False
) -> Status | None:
    query = "select status from conversations where id = $1 and user_id = $2"
    return await conn.fetchval(query + (" for update" if lock else ""), conversation_id, user_id)


async def is_interview(conn: asyncpg.Connection, conversation_id: UUID) -> bool:
    return await conn.fetchval(
        "select connection_id is not null from conversations where id = $1", conversation_id
    )


async def set_status(conn: asyncpg.Connection, conversation_id: UUID, status: Status) -> None:
    await conn.execute(
        "update conversations set status = $2 where id = $1", conversation_id, status
    )


async def claim_reply(conn: asyncpg.Connection, conversation_id: UUID) -> bool:
    """Reserve the right to answer, so two requests never answer the same message."""
    claimed = await conn.fetchval(
        """
        update conversations set reply_started_at = now()
        where id = $1 and (
            reply_started_at is null
            or reply_started_at < now() - make_interval(secs => $2)
        )
        returning true
        """,
        conversation_id,
        float(STALE_REPLY_SECONDS),
    )
    return bool(claimed)


async def release_reply(conn: asyncpg.Connection, conversation_id: UUID) -> None:
    await conn.execute(
        "update conversations set reply_started_at = null where id = $1", conversation_id
    )
