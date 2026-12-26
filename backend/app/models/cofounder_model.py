import json
from uuid import UUID

import asyncpg

from app.schemas.cofounder import Candidate, Match, Overview, Suggestion

# The latest profile that this user confirmed. Unconfirmed text is never shared.
CONFIRMED_SUMMARIES = """
    (
        select json_object_agg(topic, summary) from topics where conversation_id = (
            select id from conversations
            where user_id = u.id and profile_confirmed_at is not null
            order by created_at desc limit 1
        )
    )
"""
PERSON = "json_build_object('id', u.id, 'name', u.name, 'is_mock', u.is_mock)"


async def get_confirmed_summaries(conn: asyncpg.Connection, user_id: UUID) -> dict | None:
    summaries = await conn.fetchval(
        f"select {CONFIRMED_SUMMARIES} from users u where id = $1", user_id
    )
    return json.loads(summaries) if summaries else None


async def list_candidates(conn: asyncpg.Connection, user_id: UUID, limit: int) -> list[Candidate]:
    """Mock people who are still free and have no connection with this user yet."""
    rows = await conn.fetch(
        f"""
        select id, summaries from (
            select u.id, {CONFIRMED_SUMMARIES} as summaries from users u
            where u.is_mock and u.id <> $1 and not exists (
                select 1 from connections c
                where u.id in (c.sender_id, c.receiver_id)
                    and (c.status = 'accepted' or $1 in (c.sender_id, c.receiver_id))
            )
        ) people
        where summaries is not null order by id limit $2
        """,
        user_id,
        limit,
    )
    return [Candidate(id=row["id"], summaries=json.loads(row["summaries"])) for row in rows]


async def replace_suggestions(
    conn: asyncpg.Connection, user_id: UUID, matches: list[tuple[UUID, Match]]
) -> None:
    await conn.execute("delete from suggestions where user_id = $1", user_id)
    await conn.executemany(
        """
        insert into suggestions (user_id, person_id, position, reason, concern, introduction)
        values ($1, $2, $3, $4, $5, $6)
        """,
        [
            (user_id, person_id, position, match.reason, match.concern, match.introduction)
            for position, (person_id, match) in enumerate(matches)
        ],
    )


async def list_suggestions(conn: asyncpg.Connection, user_id: UUID) -> list[Suggestion]:
    rows = await conn.fetch(
        f"""
        select {PERSON} as person, s.reason, s.concern, s.introduction
        from suggestions s join users u on u.id = s.person_id
        where s.user_id = $1 order by s.position
        """,
        user_id,
    )
    return [Suggestion(**{**row, "person": json.loads(row["person"])}) for row in rows]


async def get_introduction(conn: asyncpg.Connection, user_id: UUID, person_id: UUID) -> str | None:
    """Return None when this person was not suggested to the user."""
    return await conn.fetchval(
        "select introduction from suggestions where user_id = $1 and person_id = $2",
        user_id,
        person_id,
    )


async def get_overview(
    conn: asyncpg.Connection, viewer_id: UUID, person_id: UUID
) -> Overview | None:
    """Return None unless the person was suggested to the viewer or is connected with them."""
    row = await conn.fetchrow(
        f"""
        select {PERSON} as person, {CONFIRMED_SUMMARIES} as summaries
        from users u where u.id = $2 and (
            exists (select 1 from suggestions where user_id = $1 and person_id = $2)
            or exists (
                select 1 from connections
                where (sender_id = $1 and receiver_id = $2)
                    or (sender_id = $2 and receiver_id = $1
                        and status not in ('declined', 'closed'))
            )
        )
        """,
        viewer_id,
        person_id,
    )
    if row is None:
        return None
    return Overview(
        person=json.loads(row["person"]), summaries=json.loads(row["summaries"] or "{}")
    )
