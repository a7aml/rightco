import asyncpg

from app import database
from app.errors import AppError

# Window in seconds -> requests allowed per client.
LIMITS = {60: 15, 86400: 400}


async def check_rate_limit(pool: asyncpg.Pool, client: str) -> None:
    async with pool.acquire() as conn:
        for window_seconds, limit in LIMITS.items():
            if await database.count_request(conn, client, window_seconds) > limit:
                raise AppError(429, "You are sending messages too quickly. Please wait a little.")
