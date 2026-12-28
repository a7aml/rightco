import ssl
from pathlib import Path
from urllib.parse import urlsplit

import asyncpg

# Public, from Supabase. The server must prove its identity with it.
CA_FILE = Path(__file__).parent / "data" / "supabase_ca.crt"
THIS_COMPUTER = {"localhost", "127.0.0.1", "::1"}


class PooledConnection(asyncpg.Connection):
    def get_reset_query(self) -> str:
        # Supabase's transaction pooler keeps no session state for us, so resetting it on
        # every release would only cost a network trip.
        return ""


def choose_ssl(database_url: str) -> ssl.SSLContext | bool:
    """Only a database on this computer may be used without a checked, encrypted connection."""
    if urlsplit(database_url).hostname in THIS_COMPUTER:
        return False
    return ssl.create_default_context(cafile=CA_FILE)


async def create_pool(database_url: str) -> asyncpg.Pool:
    # Supabase's transaction pooler does not support prepared statement caching.
    return await asyncpg.create_pool(
        database_url,
        min_size=0,
        max_size=5,
        command_timeout=10,
        timeout=10,
        ssl=choose_ssl(database_url),
        statement_cache_size=0,
        connection_class=PooledConnection,
    )
