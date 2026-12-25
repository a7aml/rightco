from uuid import UUID

import asyncpg

from app.schemas.conversation import Status

# Longer than the slowest possible reply, so a crashed request cannot block a conversation forever.
STALE_REPLY_SECONDS = 180


async def create_conversation(conn: asyncpg.Connection, user_id: UUID) -> UUID:
    return await conn.fetchval(
        "insert into conversations (user_id) values ($1) returning id", user_id
    )


async def find_latest(conn: asyncpg.Connection, user_id: UUID) -> UUID | None:
    return await conn.fetchval(
        "select id from conversations where user_id = $1 order by created_at desc limit 1", user_id
    )


async def get_status(
    conn: asyncpg.Connection, conversation_id: UUID, user_id: UUID, lock: bool = False
) -> Status | None:
    query = "select status from conversations where id = $1 and user_id = $2"
    return await conn.fetchval(query + (" for update" if lock else ""), conversation_id, user_id)


async def set_status(conn: asyncpg.Connection, conversation_id: UUID, status: Status) -> None:
    await conn.execute(
        "update conversations set status = $2 where id = $1", conversation_id, status
    )


async def claim_reply(conn: asyncpg.Connection, conversation_id: UUID, user_id: UUID) -> bool:
    """Reserve the right to answer, so two requests never answer the same message."""
    claimed = await conn.fetchval(
        """
        update conversations set reply_started_at = now()
        where id = $1 and user_id = $3 and (
            reply_started_at is null
            or reply_started_at < now() - make_interval(secs => $2)
        )
        returning true
        """,
        conversation_id,
        float(STALE_REPLY_SECONDS),
        user_id,
    )
    return bool(claimed)


async def release_reply(conn: asyncpg.Connection, conversation_id: UUID) -> None:
    await conn.execute(
        "update conversations set reply_started_at = null where id = $1", conversation_id
    )
