from collections import defaultdict
from uuid import UUID

import asyncpg

from app.schemas.conversation import ProfileChange
from app.schemas.knowledge import TopicKnowledge


async def add_changes(
    conn: asyncpg.Connection,
    conversation_id: UUID,
    message_id: int,
    changes: list[tuple[TopicKnowledge, str]],
) -> None:
    """Each change is the topic as it was, and its new summary."""
    await conn.executemany(
        """
        insert into profile_changes (
            conversation_id, message_id, topic,
            old_summary, old_understanding, old_facts, old_missing, new_summary
        )
        values ($1, $2, $3, $4, $5, $6, $7, $8)
        """,
        [
            (
                conversation_id,
                message_id,
                old.topic,
                old.summary,
                old.understanding,
                old.facts,
                old.missing,
                new_summary,
            )
            for old, new_summary in changes
        ],
    )


async def list_changes(
    conn: asyncpg.Connection, message_ids: list[int]
) -> dict[int, list[ProfileChange]]:
    """The changes that each message made."""
    rows = await conn.fetch(
        """
        select message_id, id, topic, new_summary as summary, undone_at is not null as undone
        from profile_changes where message_id = any($1::bigint[]) order by id
        """,
        message_ids,
    )
    changes = defaultdict(list)
    for row in rows:
        changes[row["message_id"]].append(ProfileChange(**row))
    return changes


async def find_change(
    conn: asyncpg.Connection, conversation_id: UUID, change_id: int
) -> asyncpg.Record | None:
    """The changed topic, and whether the profile still says what the change made of it."""
    return await conn.fetchrow(
        """
        select c.topic, c.undone_at is null and t.summary = c.new_summary as is_current
        from profile_changes c join topics t using (conversation_id, topic)
        where c.conversation_id = $1 and c.id = $2
        """,
        conversation_id,
        change_id,
    )


async def undo(conn: asyncpg.Connection, change_id: int) -> None:
    await conn.execute(
        """
        with undone as (
            update profile_changes set undone_at = now() where id = $1 returning *
        )
        update topics t set summary = old_summary, understanding = old_understanding,
            facts = old_facts, missing = old_missing, updated_at = now()
        from undone where t.conversation_id = undone.conversation_id and t.topic = undone.topic
        """,
        change_id,
    )
