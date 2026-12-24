import asyncpg


class PooledConnection(asyncpg.Connection):
    def get_reset_query(self) -> str:
        # Supabase's transaction pooler keeps no session state for us, so resetting it on
        # every release would only cost a network trip.
        return ""


async def create_pool(database_url: str) -> asyncpg.Pool:
    # Supabase's transaction pooler does not support prepared statement caching.
    return await asyncpg.create_pool(
        database_url,
        min_size=0,
        max_size=5,
        command_timeout=10,
        timeout=10,
        statement_cache_size=0,
        connection_class=PooledConnection,
    )
