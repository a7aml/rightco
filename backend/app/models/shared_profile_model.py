import json
from uuid import UUID

import asyncpg

from app.schemas.shared_profile import SharedProfile


async def save(conn: asyncpg.Connection, user_id: UUID, profile: SharedProfile) -> None:
    await conn.execute(
        """
        insert into shared_profiles (user_id, summaries) values ($1, $2)
        on conflict (user_id) do update set summaries = excluded.summaries,
            updated_at = now()
        """,
        user_id,
        json.dumps(profile.summaries),
    )


async def get(conn: asyncpg.Connection, user_id: UUID) -> SharedProfile | None:
    summaries = await conn.fetchval(
        "select summaries from shared_profiles where user_id = $1", user_id
    )
    return SharedProfile(summaries=json.loads(summaries)) if summaries else None
