from uuid import UUID

import asyncpg


async def count_request(
    conn: asyncpg.Pool | asyncpg.Connection, client: str, window_seconds: int
) -> int:
    """Count this request and return the total for the client's current window."""
    return await conn.fetchval(
        """
        insert into rate_limits as r (client, window_seconds) values ($1, $2)
        on conflict (client, window_seconds) do update set
            request_count = case
                when r.started_at < now() - make_interval(secs => r.window_seconds) then 1
                else r.request_count + 1 end,
            started_at = case
                when r.started_at < now() - make_interval(secs => r.window_seconds) then now()
                else r.started_at end
        returning request_count
        """,
        client,
        window_seconds,
    )


async def delete_expired(conn: asyncpg.Pool | asyncpg.Connection) -> None:
    await conn.execute(
        """
        delete from rate_limits
        where started_at < now() - make_interval(secs => window_seconds)
        """
    )


async def forget_user(conn: asyncpg.Connection, user_id: UUID) -> None:
    await conn.execute("delete from rate_limits where client like '%:' || $1::text", str(user_id))
