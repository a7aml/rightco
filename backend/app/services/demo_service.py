from datetime import timedelta
from uuid import UUID

import asyncpg

from app.models import connection_model, demo_model, label_model, rate_limit_model
from app.schemas.auth import User
from app.services import rate_limit_service
from app.services.auth_service import Tokens, start_login
from app.services.demo_answers import read_start

NAME = "Maya"
# As long as an unused login lasts.
LIFETIME = timedelta(days=7)


async def start(pool: asyncpg.Pool, ip: str) -> Tokens:
    """Give this visitor a new temporary account, which begins exactly like every other one."""
    await rate_limit_service.check_demo_start(pool, ip)
    await rate_limit_model.delete_expired(pool)
    async with pool.acquire() as conn, conn.transaction():
        await demo_model.delete_old_users(conn, LIFETIME)
        user_id, email = await demo_model.create_user(conn, NAME)
        await _add_people(conn, user_id)
        return await start_login(conn, User(id=user_id, name=NAME, email=email, is_demo=True))


async def _add_people(conn: asyncpg.Connection, user_id: UUID) -> None:
    """One open chat and a few waiting requests, all from Sample people."""
    begin = read_start()
    emails = [begin.chat.sender, *[request.sender for request in begin.requests]]
    ids = await demo_model.find_sample_people(conn, emails)
    people = [ids[email] for email in emails if email in ids]
    await connection_model.lock_users(conn, user_id, *people)
    await label_model.assign(conn, user_id, people)
    for person_id in people:
        await label_model.assign(conn, person_id, [user_id])
    if sender_id := ids.get(begin.chat.sender):
        await demo_model.add_chat(conn, sender_id, user_id, begin.chat)
    for request in begin.requests:
        if sender_id := ids.get(request.sender):
            suggestion = {
                "user_brings": request.sender_brings,
                "person_brings": request.receiver_brings,
                **request.model_dump(include={"concern", "question", "introduction"}),
            }
            await connection_model.create(conn, sender_id, user_id, suggestion)
