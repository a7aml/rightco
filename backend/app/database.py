from uuid import UUID

import asyncpg

from app.models import (
    AgentTurn,
    Contradiction,
    Knowledge,
    Message,
    Status,
    Topic,
    TopicKnowledge,
)

# Longer than the slowest possible reply, so a crashed request cannot block a conversation forever.
STALE_REPLY_SECONDS = 180


async def create_pool(database_url: str) -> asyncpg.Pool:
    # Supabase's transaction pooler does not support prepared statement caching.
    return await asyncpg.create_pool(
        database_url, min_size=0, max_size=5, command_timeout=10, timeout=10, statement_cache_size=0
    )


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


async def get_knowledge(conn: asyncpg.Connection, conversation_id: UUID) -> Knowledge:
    topics = await conn.fetch(
        """
        select topic, facts, missing, summary, understanding
        from topics where conversation_id = $1
        """,
        conversation_id,
    )
    contradictions = await conn.fetch(
        """
        select id, first_statement, second_statement, resolution
        from contradictions where conversation_id = $1 order by id
        """,
        conversation_id,
    )
    return Knowledge(
        topics=[TopicKnowledge(**row) for row in topics],
        contradictions=[Contradiction(**row) for row in contradictions],
    )


async def create_topics(conn: asyncpg.Connection, conversation_id: UUID) -> None:
    await conn.execute(
        """
        insert into topics (conversation_id, topic, understanding, summary, facts, missing)
        select $1, topic, 'none', '', '{}', '{}' from unnest($2::text[]) as topic
        """,
        conversation_id,
        list(Topic),
    )


async def save_learning(conn: asyncpg.Connection, conversation_id: UUID, turn: AgentTurn) -> None:
    await conn.executemany(
        """
        update topics set understanding = $3, summary = $4, facts = $5, missing = $6,
            updated_at = now()
        where conversation_id = $1 and topic = $2
        """,
        [
            (conversation_id, t.topic, t.understanding, t.summary, t.facts, t.missing)
            for t in turn.updated_topics
        ],
    )
    await conn.executemany(
        """
        insert into contradictions (conversation_id, first_statement, second_statement)
        values ($1, $2, $3)
        """,
        [(conversation_id, c.first_statement, c.second_statement) for c in turn.new_contradictions],
    )
    await conn.executemany(
        "update contradictions set resolution = $3 where conversation_id = $1 and id = $2",
        [(conversation_id, c.id, c.resolution) for c in turn.resolved_contradictions],
    )


async def count_request(conn: asyncpg.Connection, client: str, window_seconds: int) -> int:
    """Count this request and return the total for the client's current window."""
    return await conn.fetchval(
        """
        insert into rate_limits as r (client, window_seconds) values ($1, $2)
        on conflict (client, window_seconds) do update set
            request_count = case
                when r.started_at < now() - make_interval(secs => r.window_seconds) then 1
                else r.request_count + 1 end,
            started_at = case
                when r.started_at < now() - make_interval(secs => r.window_seconds) then now()
                else r.started_at end
        returning request_count
        """,
        client,
        window_seconds,
    )
