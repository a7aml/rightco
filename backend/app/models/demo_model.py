from datetime import timedelta
from uuid import UUID

import asyncpg

from app.schemas.demo import DemoChat


async def create_user(conn: asyncpg.Connection, name: str) -> tuple[UUID, str]:
    """A temporary account without a password, so nobody can ever log in to it."""
    row = await conn.fetchrow(
        """
        insert into users (name, email, password_hash, is_demo)
        values ($1, 'demo-' || gen_random_uuid() || '@demo.invalid', 'none', true)
        returning id, email
        """,
        name,
    )
    return row["id"], row["email"]


async def delete_old_users(conn: asyncpg.Connection, age: timedelta) -> None:
    """Everything that belongs to them goes too, through the foreign keys."""
    await conn.execute("delete from users where is_demo and created_at < now() - $1::interval", age)


async def find_sample_people(conn: asyncpg.Connection, emails: list[str]) -> dict[str, UUID]:
    rows = await conn.fetch(
        "select email, id from users where is_mock and email = any($1::text[])", emails
    )
    return dict(rows)


async def add_chat(
    conn: asyncpg.Connection, sender_id: UUID, receiver_id: UUID, chat: DemoChat
) -> None:
    """A chat where both already said yes. The latest messages are unread."""
    connection_id = await conn.fetchval(
        """
        insert into connections (
            sender_id, receiver_id, status, introduction, sender_brings, receiver_brings,
            alignment, interview_summary, receiver_interview_summary, sender_yes, receiver_yes
        )
        values ($1, $2, 'accepted', $3, $4, $5, $6, $7, $8, true, true) returning id
        """,
        sender_id,
        receiver_id,
        chat.introduction,
        chat.sender_brings,
        chat.receiver_brings,
        chat.alignment,
        chat.sender_summary,
        chat.receiver_summary,
    )
    ids = {"sender": sender_id, "receiver": receiver_id}
    message_ids = [
        await conn.fetchval(
            """
            insert into direct_messages (connection_id, sender_id, content, created_at)
            values ($1, $2, $3, now() - make_interval(hours => $4)) returning id
            """,
            connection_id,
            ids[side],
            text,
            hours_ago,
        )
        for side, hours_ago, text in chat.messages
    ]
    await conn.execute(
        "update connections set sender_read_id = $2, receiver_read_id = $3 where id = $1",
        connection_id,
        message_ids[-1],
        message_ids[-1 - chat.unread],
    )
