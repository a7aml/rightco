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
IS_UPDATING = """
    exists (select 1 from shared_profiles where user_id = u.id) and not exists (
        select 1 from conversations where user_id = u.id and profile_confirmed_at is not null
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
        select id, name, summaries from (
            select u.id, u.name, {CONFIRMED_SUMMARIES} as summaries from users u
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
    return [Candidate(**{**row, "summaries": json.loads(row["summaries"])}) for row in rows]


async def replace_suggestions(
    conn: asyncpg.Connection, user_id: UUID, matches: list[tuple[UUID, Match]]
) -> None:
    """People who got a connection with this user during the search are left out."""
    await conn.execute("delete from suggestions where user_id = $1", user_id)
    await conn.executemany(
        """
        insert into suggestions (
            user_id, person_id, position, reason, concern, introduction, user_brings, person_brings
        )
        select $1, $2, $3, $4, $5, $6, $7, $8 where not exists (
            select 1 from connections
            where $1 in (sender_id, receiver_id) and $2 in (sender_id, receiver_id)
        )
        """,
        [
            (
                user_id,
                person_id,
                position,
                match.reason,
                match.concern,
                match.introduction,
                match.user_brings,
                match.person_brings,
            )
            for position, (person_id, match) in enumerate(matches)
        ],
    )


async def forget_suggestions(conn: asyncpg.Connection, user_id: UUID, person_id: UUID) -> None:
    """Remove these two people from each other's suggestions."""
    await conn.execute(
        """
        delete from suggestions
        where (user_id = $1 and person_id = $2) or (user_id = $2 and person_id = $1)
        """,
        user_id,
        person_id,
    )


async def list_suggestions(conn: asyncpg.Connection, user_id: UUID) -> list[Suggestion]:
    rows = await conn.fetch(
        f"""
        select {PERSON} as person, s.reason, s.concern, s.introduction,
            s.user_brings, s.person_brings
        from suggestions s join users u on u.id = s.person_id
        where s.user_id = $1 order by s.position
        """,
        user_id,
    )
    return [Suggestion(**{**row, "person": json.loads(row["person"])}) for row in rows]


async def find_suggestion(
    conn: asyncpg.Connection, user_id: UUID, person_id: UUID
) -> asyncpg.Record | None:
    """Return None when this person was not suggested to the user."""
    return await conn.fetchrow(
        """
        select introduction, user_brings, person_brings from suggestions
        where user_id = $1 and person_id = $2
        """,
        user_id,
        person_id,
    )


async def get_overview(
    conn: asyncpg.Connection, viewer_id: UUID, person_id: UUID
) -> Overview | None:
    """Return None unless the person was suggested to the viewer or is connected with the viewer.

    It reads only the shared copy, and adds money only for a co-founder.
    """
    row = await conn.fetchrow(
        f"""
        select {PERSON} as person, {IS_UPDATING} as is_updating,
            s.summaries || case when s.money_summary <> '' and exists (
                select 1 from connections where status = 'accepted'
                    and $1 in (sender_id, receiver_id) and $2 in (sender_id, receiver_id)
            ) then jsonb_build_object('money_and_equity', s.money_summary) else '{{}}' end
                as summaries
        from users u left join shared_profiles s on s.user_id = u.id where u.id = $2 and (
            exists (select 1 from suggestions where user_id = $1 and person_id = $2)
            or exists (
                select 1 from connections
                where (sender_id = $1 and receiver_id = $2 and status <> 'ended')
                    or (sender_id = $2 and receiver_id = $1
                        and status not in ('declined', 'closed', 'ended'))
            )
        )
        """,
        viewer_id,
        person_id,
    )
    if row is None:
        return None
    return Overview(
        person=json.loads(row["person"]),
        is_updating=row["is_updating"],
        summaries=json.loads(row["summaries"] or "{}"),
    )
