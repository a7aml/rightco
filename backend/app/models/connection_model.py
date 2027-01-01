import json
from uuid import UUID

import asyncpg

from app.models.cofounder_model import IS_UPDATING, PERSON, with_label
from app.schemas.cofounder import Connection, ConnectionStatus
from app.schemas.interview import InterviewResult


async def lock_users(conn: asyncpg.Connection, *user_ids: UUID) -> None:
    """Make requests about the same people take turns. The fixed order prevents deadlocks."""
    await conn.execute(
        "select 1 from users where id = any($1::uuid[]) order by id for no key update", user_ids
    )


async def create(
    conn: asyncpg.Connection, sender_id: UUID, receiver_id: UUID, suggestion: asyncpg.Record
) -> bool:
    """Return False when these two people already have a connection."""
    created = await conn.fetchval(
        """
        insert into connections (
            sender_id, receiver_id, concern, question, introduction, sender_brings, receiver_brings
        )
        values ($1, $2, $3, $4, $5, $6, $7)
        on conflict do nothing returning true
        """,
        sender_id,
        receiver_id,
        suggestion["concern"],
        suggestion["question"],
        suggestion["introduction"],
        suggestion["user_brings"],
        suggestion["person_brings"],
    )
    return bool(created)


async def list_connections(
    conn: asyncpg.Connection, user_id: UUID, limit: int, samples_answer: bool
) -> list[Connection]:
    """Open chats come first. Requests this user no longer has to answer are left out."""
    rows = await conn.fetch(
        f"""
        select c.id, {PERSON} as person, c.sender_id = $1 as sent_by_me, c.status, c.introduction,
            case when c.sender_id = $1 then c.sender_brings else c.receiver_brings end
                as user_brings,
            case when c.sender_id = $1 then c.receiver_brings else c.sender_brings end
                as person_brings,
            c.alignment,
            {
            with_label('''case when c.sender_id = $1 then c.interview_summary
                else c.receiver_interview_summary end''')
        } as interview_summary,
            case when c.sender_id = $1 then c.sender_yes else c.receiver_yes end as i_said_yes,
            $3 and u.is_mock and c.sender_id = $1 and c.status in ('pending', 'interviewing')
                as answers_itself,
            -- Everyone else listed here can already read this on the other person's profile.
            case when c.status <> 'ended' then
                {with_label("s.summaries ->> 'project_and_stage'")} end as project,
            c.status <> 'ended' and {IS_UPDATING} as is_updating,
            -- Only the person who was interviewed can open the interview.
            (select id from conversations where connection_id = c.id and user_id = $1)
                as interview_id
        from connections c
        join users u on u.id = case when c.sender_id = $1 then c.receiver_id else c.sender_id end
        left join shared_profiles s on s.user_id = u.id
        where c.sender_id = $1 or (c.receiver_id = $1 and c.status not in ('declined', 'closed'))
        order by c.status = 'accepted' desc, c.created_at desc limit $2
        """,
        user_id,
        limit,
        samples_answer,
    )
    return [_read_connection(row) for row in rows]


def _read_connection(row: asyncpg.Record) -> Connection:
    result = None
    if row["alignment"]:
        result = InterviewResult(alignment=row["alignment"], summary=row["interview_summary"])
    return Connection(**{**row, "person": json.loads(row["person"]), "result": result})


async def find_sender(
    conn: asyncpg.Connection, connection_id: UUID, receiver_id: UUID
) -> UUID | None:
    return await conn.fetchval(
        "select sender_id from connections where id = $1 and receiver_id = $2",
        connection_id,
        receiver_id,
    )


async def find_sample_receiver(
    conn: asyncpg.Connection, connection_id: UUID, sender_id: UUID
) -> UUID | None:
    """Return None unless this user sent the request, and to a Sample person."""
    return await conn.fetchval(
        """
        select c.receiver_id from connections c join users u on u.id = c.receiver_id
        where c.id = $1 and c.sender_id = $2 and u.is_mock
        """,
        connection_id,
        sender_id,
    )


async def find_other(conn: asyncpg.Connection, connection_id: UUID, user_id: UUID) -> UUID | None:
    """The other person, or None when the user is not part of this connection."""
    return await conn.fetchval(
        """
        select case when sender_id = $2 then receiver_id else sender_id end
        from connections where id = $1 and $2 in (sender_id, receiver_id)
        """,
        connection_id,
        user_id,
    )


async def end(conn: asyncpg.Connection, connection_id: UUID) -> bool:
    """Return False when the connection was already over."""
    ended = await conn.fetchval(
        """
        update connections set status = 'ended'
        where id = $1 and status in ('pending', 'interviewing', 'interviewed', 'accepted')
        returning true
        """,
        connection_id,
    )
    return bool(ended)


async def change_status(
    conn: asyncpg.Connection, connection_id: UUID, old: ConnectionStatus, new: ConnectionStatus
) -> bool:
    """Return False when the connection was no longer in the old status."""
    changed = await conn.fetchval(
        "update connections set status = $3 where id = $1 and status = $2 returning true",
        connection_id,
        old,
        new,
    )
    return bool(changed)


async def say_yes(conn: asyncpg.Connection, connection_id: UUID, user_id: UUID) -> bool:
    """The chat opens with the second yes. Return False when nobody can decide any more."""
    saved = await conn.fetchval(
        """
        update connections set
            sender_yes = sender_yes or sender_id = $2,
            receiver_yes = receiver_yes or receiver_id = $2,
            status = case when (sender_yes or sender_id = $2) and (receiver_yes or receiver_id = $2)
                then 'accepted' else status end
        where id = $1 and status = 'interviewed' returning true
        """,
        connection_id,
        user_id,
    )
    return bool(saved)
