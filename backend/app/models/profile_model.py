from uuid import UUID

import asyncpg

from app.schemas.knowledge import Topic
from app.schemas.profile import Profile


async def get_profile(
    conn: asyncpg.Connection, conversation_id: UUID, user_id: UUID
) -> Profile | None:
    profile = await conn.fetchval(
        """
        select json_build_object(
            'status', status,
            'confirmed', profile_confirmed_at is not null,
            'topics', (
                select coalesce(json_agg(t), '[]') from (
                    select topic, understanding, summary
                    from topics where conversation_id = $1
                ) t
            )
        )
        from conversations where id = $1 and user_id = $2 and connection_id is null
        """,
        conversation_id,
        user_id,
    )
    return Profile.model_validate_json(profile) if profile else None


async def save_summary(
    conn: asyncpg.Connection, conversation_id: UUID, topic: Topic, summary: str
) -> None:
    """Save the edit and clear the confirmation, which was for the old text."""
    await conn.execute(
        """
        with unconfirmed as (
            update conversations set profile_confirmed_at = null where id = $1
        )
        update topics set summary = $3, updated_at = now()
        where conversation_id = $1 and topic = $2
        """,
        conversation_id,
        topic,
        summary,
    )


async def confirm(conn: asyncpg.Connection, conversation_id: UUID) -> None:
    await conn.execute(
        "update conversations set profile_confirmed_at = now() where id = $1", conversation_id
    )
