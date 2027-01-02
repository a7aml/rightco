import json
from uuid import UUID

import asyncpg

from app.models.label_model import label_of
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
# These need the viewer as $1.
LABEL = label_of("$1", "u.id")
PERSON = f"""
    json_build_object('id', u.id, 'name', {LABEL}, 'is_mock', u.is_mock, 'experience', u.experience)
"""


def with_label(text: str) -> str:
    """SQL for a saved text in which the viewer reads the letter of the other person."""
    return f"replace({text}, '[name]', {LABEL})"


async def get_confirmed_summaries(conn: asyncpg.Connection, user_id: UUID) -> dict | None:
    summaries = await conn.fetchval(
        f"select {CONFIRMED_SUMMARIES} from users u where id = $1", user_id
    )
    return json.loads(summaries) if summaries else None


async def list_candidates(conn: asyncpg.Connection, user_id: UUID, limit: int) -> list[Candidate]:
    """Sample people who have no connection with this user yet."""
    rows = await conn.fetch(
        f"""
        select id, name, experience, summaries from (
            select u.id, u.name, u.experience, {CONFIRMED_SUMMARIES} as summaries from users u
            where u.is_mock and u.id <> $1 and not exists (
                select 1 from connections c
                where u.id in (c.sender_id, c.receiver_id) and $1 in (c.sender_id, c.receiver_id)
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
            user_id, person_id, position, reason, concern, question, introduction, user_brings,
            person_brings
        )
        select $1, $2, $3, $4, $5, $6, $7, $8, $9 where not exists (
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
                match.question,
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
        select {PERSON} as person, {with_label("s.reason")} as reason,
            {with_label("s.concern")} as concern, s.introduction,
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
        select concern, question, introduction, user_brings, person_brings from suggestions
        where user_id = $1 and person_id = $2
        """,
        user_id,
        person_id,
    )


async def get_overview(
    conn: asyncpg.Connection, viewer_id: UUID, person_id: UUID
) -> Overview | None:
    """Return None unless the person was suggested to the viewer or is connected with the viewer.

    It reads only the shared copy, which never holds Money.
    """
    row = await conn.fetchrow(
        f"""
        select {PERSON} as person, {IS_UPDATING} as is_updating,
            {with_label("s.summaries::text")} as summaries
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
