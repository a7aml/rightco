from uuid import UUID

import asyncpg

from app.schemas.conversation import Status

# Longer than the slowest possible reply, so a crashed request cannot block a conversation forever.
STALE_REPLY_SECONDS = 180


async def create_conversation(conn: asyncpg.Connection) -> UUID:
    return await conn.fetchval("insert into conversations default values returning id")


async def get_status(
    conn: asyncpg.Connection, conversation_id: UUID, lock: bool = False
) -> Status | None:
    query = "select status from conversations where id = $1"
    return await conn.fetchval(query + (" for update" if lock else ""), conversation_id)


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
