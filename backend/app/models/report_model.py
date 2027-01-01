import json
from uuid import UUID

import asyncpg

from app.models.cofounder_model import LABEL
from app.schemas.report import Category, Report, ReportStatus, ReviewReport


async def knows(conn: asyncpg.Connection, user_id: UUID, person_id: UUID) -> bool:
    """True when the person was suggested to the user, or the two ever had a connection."""
    return await conn.fetchval(
        """
        select exists (select 1 from suggestions where user_id = $1 and person_id = $2)
            or exists (
                select 1 from connections
                where least(sender_id, receiver_id) = least($1::uuid, $2::uuid)
                    and greatest(sender_id, receiver_id) = greatest($1::uuid, $2::uuid)
            )
        """,
        user_id,
        person_id,
    )


async def add(
    conn: asyncpg.Connection,
    user_id: UUID,
    category: Category,
    details: str,
    person_id: UUID | None,
    copied_messages: int,
) -> None:
    """The latest messages are copied, because the chat can be gone before anyone reads this."""
    await conn.execute(
        """
        insert into reports (reporter_id, reported_id, category, details, chat_copy)
        select $1, $4, $2, $3, coalesce(json_agg(m order by m.created_at), '[]') from (
            select d.sender_id = $1 as is_reporter, d.content, d.created_at
            from direct_messages d join connections c on c.id = d.connection_id
            where least(c.sender_id, c.receiver_id) = least($1::uuid, $4::uuid)
                and greatest(c.sender_id, c.receiver_id) = greatest($1::uuid, $4::uuid)
            order by d.id desc limit $5
        ) m
        """,
        user_id,
        category,
        details,
        person_id,
        copied_messages,
    )


async def list_own(conn: asyncpg.Connection, user_id: UUID, limit: int) -> list[Report]:
    rows = await conn.fetch(
        f"""
        select r.id, r.category, r.details, r.status, r.answer, r.created_at,
            case when u.id is not null then {LABEL} end as person_name
        from reports r left join users u on u.id = r.reported_id
        where r.reporter_id = $1 order by r.id desc limit $2
        """,
        user_id,
        limit,
    )
    return [Report(**row) for row in rows]


async def list_for_review(
    conn: asyncpg.Connection, solved: bool, limit: int, before: int | None
) -> list[ReviewReport]:
    rows = await conn.fetch(
        """
        select r.id, r.category, r.details, r.status, r.answer, r.created_at,
            p.name as person_name, u.name as reporter_name, r.chat_copy as messages
        from reports r join users u on u.id = r.reporter_id
        left join users p on p.id = r.reported_id
        where (r.status = 'solved') = $1 and ($2::bigint is null or r.id < $2)
        order by r.id desc limit $3
        """,
        solved,
        before,
        limit,
    )
    return [ReviewReport(**{**row, "messages": json.loads(row["messages"])}) for row in rows]


async def review(
    conn: asyncpg.Connection, report_id: int, status: ReportStatus, answer: str
) -> bool:
    """Return False when there is no such report."""
    changed = await conn.fetchval(
        "update reports set status = $2, answer = $3 where id = $1 returning true",
        report_id,
        status,
        answer,
    )
    return bool(changed)
