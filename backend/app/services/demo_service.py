from datetime import timedelta
from uuid import UUID

import asyncpg

from app.models import demo_model, direct_message_model, rate_limit_model
from app.schemas.auth import User
from app.services import rate_limit_service
from app.services.auth_service import Tokens, start_login
from app.services.demo_answers import FIRST

NAME = "Maya"
HELLO = "Sample: Hi! I read about your stock app. Which cafe uses it the most?"
# As long as an unused login lasts.
LIFETIME = timedelta(days=7)


async def start(pool: asyncpg.Pool, ip: str) -> Tokens:
    """Give this visitor a new temporary account, which begins empty like every other one."""
    await rate_limit_service.check_demo_start(pool, ip)
    await rate_limit_model.delete_expired(pool)
    async with pool.acquire() as conn, conn.transaction():
        await demo_model.delete_old_users(conn, LIFETIME)
        user_id, email = await demo_model.create_user(conn, NAME)
        return await start_login(conn, User(id=user_id, name=NAME, email=email, is_demo=True))


async def say_hello(
    conn: asyncpg.Connection, connection_id: UUID, user_id: UUID, sample_id: UUID
) -> None:
    """A first message from a Sample person. It asks about Maya's app, so only Maya gets it."""
    if await demo_model.has_said(conn, user_id, FIRST):
        await direct_message_model.add_message(conn, connection_id, sample_id, HELLO)
