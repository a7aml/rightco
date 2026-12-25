from datetime import timedelta
from uuid import UUID

import asyncpg

from app.schemas.auth import User


async def create_login(conn: asyncpg.Connection, user_id: UUID) -> UUID:
    return await conn.fetchval("insert into logins (user_id) values ($1) returning id", user_id)


async def lock_login(conn: asyncpg.Connection, token_hash: bytes) -> tuple[UUID, User] | None:
    """Find the login a refresh token belongs to, and make other requests for it wait."""
    row = await conn.fetchrow(
        """
        select l.id as login_id, u.id, u.name, u.email
        from logins l join users u on u.id = l.user_id
        where l.id = (select login_id from refresh_tokens where token_hash = $1)
        for update of l
        """,
        token_hash,
    )
    if row is None:
        return None
    return row["login_id"], User(id=row["id"], name=row["name"], email=row["email"])


async def get_token_state(
    conn: asyncpg.Connection, token_hash: bytes
) -> tuple[bool, timedelta | None]:
    """Return whether the token is expired, and how long ago it was used."""
    row = await conn.fetchrow(
        """
        select expires_at <= now() as expired, clock_timestamp() - used_at as used_ago
        from refresh_tokens where token_hash = $1
        """,
        token_hash,
    )
    return row["expired"], row["used_ago"]


async def add_token(
    conn: asyncpg.Connection,
    login_id: UUID,
    token_hash: bytes,
    lifetime: timedelta,
    login_lifetime: timedelta,
) -> None:
    await conn.execute(
        """
        insert into refresh_tokens (token_hash, login_id, expires_at)
        select $2, id, least(now() + $3::interval, created_at + $4::interval)
        from logins where id = $1
        """,
        login_id,
        token_hash,
        lifetime,
        login_lifetime,
    )


async def mark_used(conn: asyncpg.Connection, token_hash: bytes) -> None:
    await conn.execute(
        "update refresh_tokens set used_at = clock_timestamp() where token_hash = $1", token_hash
    )


async def delete_login(conn: asyncpg.Connection, login_id: UUID) -> None:
    await conn.execute("delete from logins where id = $1", login_id)


async def delete_login_of_token(conn: asyncpg.Connection, token_hash: bytes) -> None:
    await conn.execute(
        """
        delete from logins
        where id = (select login_id from refresh_tokens where token_hash = $1)
        """,
        token_hash,
    )


async def delete_all_logins(conn: asyncpg.Connection, user_id: UUID) -> None:
    await conn.execute("delete from logins where user_id = $1", user_id)


async def delete_expired_logins(conn: asyncpg.Connection, user_id: UUID) -> None:
    await conn.execute(
        """
        delete from logins l where user_id = $1 and not exists (
            select 1 from refresh_tokens where login_id = l.id and expires_at > now()
        )
        """,
        user_id,
    )
