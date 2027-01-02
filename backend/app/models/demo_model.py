from datetime import timedelta
from uuid import UUID

import asyncpg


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


async def has_said(conn: asyncpg.Connection, user_id: UUID, text: str) -> bool:
    """Whether this visitor of the demo sent exactly this text to the agent."""
    return await conn.fetchval(
        """
        select exists (
            select 1 from users u join conversations c on c.user_id = u.id
            join messages m on m.conversation_id = c.id
            where u.id = $1 and u.is_demo and m.role = 'user' and m.content = $2
        )
        """,
        user_id,
        text,
    )
