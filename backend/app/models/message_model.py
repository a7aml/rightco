from uuid import UUID

import asyncpg

from app.schemas.conversation import Message, Reply, Status
from app.schemas.handover import Handover
from app.schemas.knowledge import Topic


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


async def add_user_message(
    conn: asyncpg.Connection, conversation_id: UUID, content: str
) -> Message:
    """Save the message, reopen a stopped conversation and claim the reply."""
    row = await conn.fetchrow(
        """
        with claimed as (
            -- A finished profile stays finished while the user talks about it.
            update conversations set reply_started_at = now(),
                status = case when status = 'completed' then status else 'active' end
            where id = $1
        )
        insert into messages (conversation_id, role, content) values ($1, 'user', $2)
        returning id, role, content
        """,
        conversation_id,
        content,
    )
    return Message(**row)


async def add_reply(
    conn: asyncpg.Connection,
    conversation_id: UUID,
    content: str,
    status: Status,
    handover: Handover,
    asked_topic: Topic | None = None,
) -> Reply:
    """Save the reply, update the status and release the claim."""
    row = await conn.fetchrow(
        """
        with finished as (
            -- A stop clicked while the agent was thinking still counts.
            update conversations set reply_started_at = null,
                status = case when status = 'active' then $3 else status end
            where id = $1 returning status
        )
        insert into messages (conversation_id, role, content, handover, asked_topic)
        select $1, 'agent', $2, $4, $5 from finished
        returning id, role, content, handover, asked_topic, (select status from finished) as status
        """,
        conversation_id,
        content,
        status,
        handover,
        asked_topic,
    )
    return Reply(status=row["status"], message=Message(**row))


async def has_user_message(conn: asyncpg.Connection, conversation_id: UUID) -> bool:
    return await conn.fetchval(
        "select exists (select 1 from messages where conversation_id = $1 and role = 'user')",
        conversation_id,
    )


async def list_messages(
    conn: asyncpg.Connection, conversation_id: UUID, limit: int, before: int | None = None
) -> list[Message]:
    """Return the latest messages, oldest first."""
    rows = await conn.fetch(
        """
        select id, role, content, handover, asked_topic from messages
        where conversation_id = $1 and ($2::bigint is null or id < $2)
        order by id desc limit $3
        """,
        conversation_id,
        before,
        limit,
    )
    return [Message(**row) for row in reversed(rows)]
