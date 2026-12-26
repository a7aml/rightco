import json
from uuid import UUID

import asyncpg

from app.models.cofounder_model import PERSON
from app.schemas.cofounder import Connection


async def lock_users(conn: asyncpg.Connection, *user_ids: UUID) -> None:
    """Make requests about the same people take turns. The fixed order prevents deadlocks."""
    await conn.execute(
        "select 1 from users where id = any($1::uuid[]) order by id for no key update", user_ids
    )


async def has_cofounder(conn: asyncpg.Connection, user_id: UUID) -> bool:
    return await conn.fetchval(
        """
        select exists (
            select 1 from connections
            where $1 in (sender_id, receiver_id) and status = 'accepted'
        )
        """,
        user_id,
    )


async def are_cofounders(conn: asyncpg.Connection, user_id: UUID, person_id: UUID) -> bool:
    return await conn.fetchval(
        """
        select exists (
            select 1 from connections where status = 'accepted'
                and $1 in (sender_id, receiver_id) and $2 in (sender_id, receiver_id)
        )
        """,
        user_id,
        person_id,
    )


async def create(
    conn: asyncpg.Connection, sender_id: UUID, receiver_id: UUID, introduction: str
) -> bool:
    """Return False when these two people already have a connection."""
    created = await conn.fetchval(
        """
        insert into connections (sender_id, receiver_id, introduction) values ($1, $2, $3)
        on conflict do nothing returning true
        """,
        sender_id,
        receiver_id,
        introduction,
    )
    return bool(created)


async def list_connections(conn: asyncpg.Connection, user_id: UUID, limit: int) -> list[Connection]:
    """The co-founder comes first. Requests this user no longer has to answer are left out."""
    rows = await conn.fetch(
        f"""
        select c.id, {PERSON} as person, c.sender_id = $1 as sent_by_me, c.status, c.introduction
        from connections c
        join users u on u.id = case when c.sender_id = $1 then c.receiver_id else c.sender_id end
        where c.sender_id = $1 or (c.receiver_id = $1 and c.status in ('pending', 'accepted'))
        order by c.status = 'accepted' desc, c.created_at desc limit $2
        """,
        user_id,
        limit,
    )
    return [Connection(**{**row, "person": json.loads(row["person"])}) for row in rows]


async def find_sender(
    conn: asyncpg.Connection, connection_id: UUID, receiver_id: UUID
) -> UUID | None:
    return await conn.fetchval(
        "select sender_id from connections where id = $1 and receiver_id = $2",
        connection_id,
        receiver_id,
    )


async def answer(conn: asyncpg.Connection, connection_id: UUID, status: str) -> bool:
    """Return False when the request was already answered or closed."""
    answered = await conn.fetchval(
        """
        update connections set status = $2
        where id = $1 and status = 'pending' returning true
        """,
        connection_id,
        status,
    )
    return bool(answered)


async def close_pending(conn: asyncpg.Connection, *user_ids: UUID) -> None:
    await conn.execute(
        """
        update connections set status = 'closed'
        where status = 'pending'
            and (sender_id = any($1::uuid[]) or receiver_id = any($1::uuid[]))
        """,
        user_ids,
    )
