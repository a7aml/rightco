from uuid import UUID

import asyncpg

from app.schemas.auth import User

Database = asyncpg.Pool | asyncpg.Connection


async def create_user(
    conn: asyncpg.Connection, name: str, email: str, password_hash: str
) -> UUID | None:
    """Return None when the email already has an account."""
    return await conn.fetchval(
        """
        insert into users (name, email, password_hash, privacy_accepted_at)
        values ($1, $2, $3, now())
        on conflict (email) do nothing returning id
        """,
        name,
        email,
        password_hash,
    )


async def get_name(conn: asyncpg.Connection, user_id: UUID) -> str:
    return await conn.fetchval("select name from users where id = $1", user_id)


async def lock_user(conn: asyncpg.Connection, user_id: UUID) -> None:
    """Make this user's other requests that also lock wait until the transaction ends."""
    await conn.execute("select from users where id = $1 for no key update", user_id)


async def find_by_email(conn: asyncpg.Connection, email: str) -> tuple[User, str] | None:
    """Return the user and their password hash."""
    row = await conn.fetchrow(
        "select id, name, email, is_admin, password_hash from users where email = $1", email
    )
    if row is None:
        return None
    return User(**row), row["password_hash"]


async def is_admin(conn: asyncpg.Pool, user_id: UUID) -> bool:
    return bool(await conn.fetchval("select is_admin from users where id = $1", user_id))


async def is_demo(conn: Database, user_id: UUID) -> bool:
    return bool(await conn.fetchval("select is_demo from users where id = $1", user_id))


async def is_mock(conn: asyncpg.Connection, user_id: UUID) -> bool:
    return bool(await conn.fetchval("select is_mock from users where id = $1", user_id))


async def get_password_hash(conn: asyncpg.Connection, user_id: UUID) -> str | None:
    return await conn.fetchval("select password_hash from users where id = $1", user_id)


async def delete_user(conn: asyncpg.Connection, user_id: UUID) -> None:
    """Everything that belongs to the user goes too, through the foreign keys."""
    await conn.execute("delete from users where id = $1", user_id)
