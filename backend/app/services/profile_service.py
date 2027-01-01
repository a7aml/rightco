from uuid import UUID

import asyncpg

from app.errors import AppError
from app.models import (
    conversation_model,
    profile_change_model,
    profile_model,
    shared_profile_model,
    user_model,
)
from app.schemas.conversation import Status
from app.schemas.knowledge import Topic
from app.schemas.profile import Profile
from app.schemas.shared_profile import SharedProfile
from app.services import share_service
from app.services.conversation_service import NOT_FOUND, require_open, require_status
from app.services.openai_service import OpenAIFailure, OpenAIService
from app.services.wording import ANY_FOUNDER, fill_name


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


async def confirm(
    pool: asyncpg.Pool, openai: OpenAIService, conversation_id: UUID, user_id: UUID
) -> None:
    """Share the profile as it is now. Later edits stay private until the next confirmation."""
    async with pool.acquire() as conn, conn.transaction():
        profile = await _get_finished_profile(conn, conversation_id, user_id)
        name = await user_model.get_name(conn, user_id)
    if profile.confirmed:
        return
    try:
        shared = await share_service.rewrite(openai, name, _summaries(profile))
    except OpenAIFailure as error:
        raise AppError(503, "We could not confirm your profile just now. Try again.") from error
    async with pool.acquire() as conn, conn.transaction():
        now = await _get_finished_profile(conn, conversation_id, user_id)
        if _summaries(now) != _summaries(profile):
            raise AppError(409, "Your profile has just changed. Please read and confirm it again.")
        await profile_model.confirm(conn, conversation_id)
        await shared_profile_model.save(conn, user_id, shared)


async def load_shared(pool: asyncpg.Pool, user_id: UUID) -> SharedProfile | None:
    """Every reader has another letter for this user, so the user reads "this founder"."""
    async with pool.acquire() as conn:
        shared = await shared_profile_model.get(conn, user_id)
    if shared is None:
        return None
    texts = {topic: fill_name(text, ANY_FOUNDER) for topic, text in shared.summaries.items()}
    return SharedProfile(summaries=texts)


async def _get_finished_profile(
    conn: asyncpg.Connection, conversation_id: UUID, user_id: UUID
) -> Profile:
    if await _require_profile(conn, conversation_id, user_id) != "completed":
        raise AppError(409, "Finish the conversation before you confirm your profile.")
    return await profile_model.get_profile(conn, conversation_id, user_id)


def _summaries(profile: Profile) -> dict[Topic, str]:
    return {topic.topic: topic.summary for topic in profile.topics}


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
