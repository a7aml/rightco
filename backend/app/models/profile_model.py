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
            -- Profiles confirmed before there was a shared copy need a new confirmation.
            'confirmed', profile_confirmed_at is not null
                and exists (select 1 from shared_profiles where user_id = $2),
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
    """The user's words replace the agent's notes too, so the two can never disagree."""
    await conn.execute(
        """
        update topics set summary = $3, facts = array[$3], missing = '{}', updated_at = now(),
            understanding = case when understanding = 'none' then 'partial' else understanding end
        where conversation_id = $1 and topic = $2
        """,
        conversation_id,
        topic,
        summary,
    )


async def clear_confirmation(conn: asyncpg.Connection, conversation_id: UUID) -> None:
    """The user confirmed the text as it was, so any change needs a new confirmation."""
    await conn.execute(
        "update conversations set profile_confirmed_at = null where id = $1", conversation_id
    )


async def move_confirmation(conn: asyncpg.Connection, old_id: UUID, new_id: UUID) -> None:
    await conn.execute(
        """
        update conversations set profile_confirmed_at = (
            select profile_confirmed_at from conversations where id = $1
        ) where id = $2
        """,
        old_id,
        new_id,
    )
    await clear_confirmation(conn, old_id)


async def confirm(conn: asyncpg.Connection, conversation_id: UUID) -> None:
    await conn.execute(
        "update conversations set profile_confirmed_at = now() where id = $1", conversation_id
    )
