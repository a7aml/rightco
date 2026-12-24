import asyncpg


async def create_pool(database_url: str) -> asyncpg.Pool:
    # Supabase's transaction pooler does not support prepared statement caching.
    return await asyncpg.create_pool(
        database_url, min_size=0, max_size=5, command_timeout=10, timeout=10, statement_cache_size=0
    )
