from uuid import UUID

import asyncpg

from app.errors import AppError
from app.models import account_model, rate_limit_model, user_model
from app.services import password_service


async def export(pool: asyncpg.Pool, user_id: UUID) -> str:
    async with pool.acquire() as conn:
        return await account_model.export(conn, user_id)


async def delete(pool: asyncpg.Pool, user_id: UUID, password: str) -> None:
    """The password is asked again, so an unlocked computer is not enough to delete an account."""
    async with pool.acquire() as conn:
        password_hash = await user_model.get_password_hash(conn, user_id)
    if not await password_service.verify_password(password, password_hash):
        # Not 401, because the login itself is fine.
        raise AppError(403, "The password is wrong.")
    async with pool.acquire() as conn, conn.transaction():
        await user_model.delete_user(conn, user_id)
        await rate_limit_model.forget_user(conn, user_id)
