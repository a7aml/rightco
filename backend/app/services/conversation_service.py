from uuid import UUID

import asyncpg

from app.errors import AppError
from app.models import conversation_model, knowledge_model, message_model
from app.schemas.agent import AgentTurn
from app.schemas.conversation import ConversationView, Reply, Status
from app.schemas.knowledge import Knowledge
from app.services import agent_service
from app.services.openai_service import OpenAIFailure, OpenAIService
from app.services.prompt import GREETING

PAGE_SIZE = 50
# Older messages reach the agent through what it has already learned.
CONTEXT_MESSAGES = 60


async def start(pool: asyncpg.Pool) -> ConversationView:
    async with pool.acquire() as conn, conn.transaction():
        conversation_id = await conversation_model.create_conversation(conn)
        await knowledge_model.create_topics(conn, conversation_id)
        greeting = await message_model.add_message(conn, conversation_id, "agent", GREETING)
    return ConversationView(
        id=str(conversation_id), status="active", messages=[greeting], has_more=False
    )


async def load(pool: asyncpg.Pool, conversation_id: UUID, before: int | None) -> ConversationView:
    async with pool.acquire() as conn:
        status = await _require_status(conn, conversation_id)
        messages = await message_model.list_messages(conn, conversation_id, PAGE_SIZE + 1, before)
    return ConversationView(
        id=str(conversation_id),
        status=status,
        messages=messages[-PAGE_SIZE:],
        has_more=len(messages) > PAGE_SIZE,
    )


async def load_knowledge(pool: asyncpg.Pool, conversation_id: UUID) -> Knowledge:
    async with pool.acquire() as conn:
        await _require_status(conn, conversation_id)
        return await knowledge_model.get_knowledge(conn, conversation_id)


async def send_message(
    pool: asyncpg.Pool, openai: OpenAIService, conversation_id: UUID, content: str
) -> Reply:
    """Save the message before calling OpenAI, so a failure never loses it."""
    async with pool.acquire() as conn, conn.transaction():
        status = await _require_status(conn, conversation_id, lock=True)
        if status == "completed":
            raise AppError(409, "This conversation is finished.")
        if await _is_waiting_for_reply(conn, conversation_id):
            raise AppError(409, "Your last message has not been answered yet.")
        await message_model.add_message(conn, conversation_id, "user", content)
        await conversation_model.set_status(conn, conversation_id, "active")
    return await reply(pool, openai, conversation_id)


async def reply(pool: asyncpg.Pool, openai: OpenAIService, conversation_id: UUID) -> Reply:
    """Answer the latest user message."""
    async with pool.acquire() as conn:
        await _require_status(conn, conversation_id)
        if not await conversation_model.claim_reply(conn, conversation_id):
            raise AppError(409, "The agent is still answering.")
    try:
        return await _generate_reply(pool, openai, conversation_id)
    finally:
        async with pool.acquire() as conn:
            await conversation_model.release_reply(conn, conversation_id)


async def stop(pool: asyncpg.Pool, conversation_id: UUID) -> None:
    async with pool.acquire() as conn, conn.transaction():
        if await _require_status(conn, conversation_id, lock=True) == "active":
            await conversation_model.set_status(conn, conversation_id, "stopped")


async def _generate_reply(
    pool: asyncpg.Pool, openai: OpenAIService, conversation_id: UUID
) -> Reply:
    async with pool.acquire() as conn:
        if not await _is_waiting_for_reply(conn, conversation_id):
            raise AppError(409, "There is no message to answer.")
        knowledge = await knowledge_model.get_knowledge(conn, conversation_id)
        messages = await message_model.list_messages(conn, conversation_id, CONTEXT_MESSAGES)
    try:
        turn = await agent_service.next_turn(openai, knowledge, messages)
    except OpenAIFailure as error:
        raise AppError(
            503, "The agent could not answer just now. Your message is saved."
        ) from error
    async with pool.acquire() as conn, conn.transaction():
        # A stop clicked while the agent was thinking still counts.
        status = await _require_status(conn, conversation_id, lock=True)
        if status == "active":
            status = _status_after(turn)
        await knowledge_model.save_learning(conn, conversation_id, turn)
        message = await message_model.add_message(conn, conversation_id, "agent", turn.reply)
        await conversation_model.set_status(conn, conversation_id, status)
    return Reply(status=status, message=message)


def _status_after(turn: AgentTurn) -> Status:
    if turn.user_wants_to_stop:
        return "stopped"
    return "completed" if turn.next_move == "finish" else "active"


async def _require_status(
    conn: asyncpg.Connection, conversation_id: UUID, lock: bool = False
) -> Status:
    status = await conversation_model.get_status(conn, conversation_id, lock)
    if status is None:
        raise AppError(404, "We could not find this conversation.")
    return status


async def _is_waiting_for_reply(conn: asyncpg.Connection, conversation_id: UUID) -> bool:
    latest = await message_model.list_messages(conn, conversation_id, limit=1)
    return bool(latest) and latest[0].role == "user"
