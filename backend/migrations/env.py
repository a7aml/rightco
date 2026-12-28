import asyncio
from uuid import uuid4

import asyncpg
from alembic import context
from sqlalchemy import Connection
from sqlalchemy.ext.asyncio import create_async_engine
from sqlalchemy.pool import NullPool

from app.config import get_settings
from app.database import choose_ssl


def run_migrations(connection: Connection) -> None:
    context.configure(connection=connection)
    with context.begin_transaction():
        context.run_migrations()


async def main() -> None:
    # Tests pass their own URL, so they never migrate the real database.
    url = context.config.attributes.get("database_url")
    url = url or get_settings().database_url.get_secret_value()

    async def connect(**_) -> asyncpg.Connection:
        return await asyncpg.connect(url, timeout=10, statement_cache_size=0, ssl=choose_ssl(url))

    engine = create_async_engine(
        "postgresql+asyncpg://",
        poolclass=NullPool,
        connect_args={
            "async_creator_fn": connect,
            # The transaction pooler shares connections, so nothing may be cached and
            # statement names must never repeat.
            "prepared_statement_cache_size": 0,
            "prepared_statement_name_func": lambda: f"alembic_{uuid4()}",
        },
    )
    async with engine.connect() as connection:
        await connection.run_sync(run_migrations)
    await engine.dispose()


asyncio.run(main())
