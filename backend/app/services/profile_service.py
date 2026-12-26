from uuid import UUID

import asyncpg

from app.errors import AppError
from app.models import conversation_model, profile_change_model, profile_model
from app.schemas.conversation import Status
from app.schemas.knowledge import Topic
from app.schemas.profile import Profile
from app.services.conversation_service import NOT_FOUND, require_open, require_status


async def load(pool: asyncpg.Pool, conversation_id: UUID, user_id: UUID) -> Profile:
    async with pool.acquire() as conn:
        profile = await profile_model.get_profile(conn, conversation_id, user_id)
    if profile is None:
        raise AppError(404, NOT_FOUND)
    if profile.status != "completed":
        _hide_real_need(profile)
    return profile


async def edit(
    pool: asyncpg.Pool, conversation_id: UUID, user_id: UUID, topic: Topic, summary: str
) -> None:
    async with pool.acquire() as conn, conn.transaction():
        status = await _require_profile(conn, conversation_id, user_id)
        if topic == Topic.REAL_NEED and status != "completed":
            raise AppError(409, "You can change this once the conversation is finished.")
        await profile_model.save_summary(conn, conversation_id, topic, summary)
        await profile_model.clear_confirmation(conn, conversation_id)


async def undo(pool: asyncpg.Pool, conversation_id: UUID, user_id: UUID, change_id: int) -> None:
    """Bring back what a topic said before the agent changed it."""
    async with pool.acquire() as conn, conn.transaction():
        status = await require_open(conn, conversation_id, user_id, lock=True)
        change = await profile_change_model.find_change(conn, conversation_id, change_id)
        if change is None or (change["topic"] == Topic.REAL_NEED and status != "completed"):
            raise AppError(404, "We could not find this change.")
        if not change["is_current"]:
            raise AppError(409, "This has changed again since, so it cannot be undone.")
        await profile_change_model.undo(conn, change_id)
        await profile_model.clear_confirmation(conn, conversation_id)


async def confirm(pool: asyncpg.Pool, conversation_id: UUID, user_id: UUID) -> None:
    async with pool.acquire() as conn, conn.transaction():
        if await _require_profile(conn, conversation_id, user_id) != "completed":
            raise AppError(409, "Finish the conversation before you confirm your profile.")
        await profile_model.confirm(conn, conversation_id)


def _hide_real_need(profile: Profile) -> None:
    """The agent's conclusion is still changing, and is revealed when the conversation ends."""
    for topic in profile.topics:
        if topic.topic == Topic.REAL_NEED:
            topic.summary = ""


async def _require_profile(
    conn: asyncpg.Connection, conversation_id: UUID, user_id: UUID
) -> Status:
    """An interview has no profile, and an older chat no longer has the current one."""
    await require_status(conn, conversation_id, user_id, lock=True)
    if await conversation_model.is_interview(conn, conversation_id):
        raise AppError(404, NOT_FOUND)
    return await require_open(conn, conversation_id, user_id)
