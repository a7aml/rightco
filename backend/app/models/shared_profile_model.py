import json
from uuid import UUID

import asyncpg

from app.schemas.shared_profile import SharedProfile


async def save(conn: asyncpg.Connection, user_id: UUID, profile: SharedProfile) -> None:
    await conn.execute(
        """
        insert into shared_profiles (user_id, summaries, money_summary) values ($1, $2, $3)
        on conflict (user_id) do update set summaries = excluded.summaries,
            money_summary = excluded.money_summary, updated_at = now()
        """,
        user_id,
        json.dumps(profile.summaries),
        profile.money_summary,
    )


async def get(conn: asyncpg.Connection, user_id: UUID) -> SharedProfile | None:
    row = await conn.fetchrow(
        "select summaries, money_summary from shared_profiles where user_id = $1", user_id
    )
    if row is None:
        return None
    return SharedProfile(summaries=json.loads(row["summaries"]), money_summary=row["money_summary"])
