from collections.abc import AsyncIterator
from functools import partial
from uuid import UUID

import asyncpg

from app.errors import AppError
from app.models import conversation_model, knowledge_model, message_model
from app.schemas.agent import AgentTurn
from app.schemas.conversation import ConversationView, Message, Reply, ReplyEvent, Status
from app.schemas.knowledge import Knowledge
from app.services import agent_service
from app.services.openai_service import OpenAIFailure, OpenAIService
from app.services.prompt import GREETING
from app.services.reply_stream import OnText, stream_reply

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
) -> AsyncIterator[ReplyEvent]:
    """Save the message before calling OpenAI, so a failure never loses it."""
    async with pool.acquire() as conn, conn.transaction():
        status = await _require_status(conn, conversation_id, lock=True)
        if status == "completed":
            raise AppError(409, "This conversation is finished.")
        history = await message_model.list_messages(conn, conversation_id, CONTEXT_MESSAGES)
        if _is_waiting_for_reply(history):
            raise AppError(409, "Your last message has not been answered yet.")
        knowledge = await knowledge_model.get_knowledge(conn, conversation_id)
        message = await message_model.add_user_message(conn, conversation_id, content)
    messages = [*history, message][-CONTEXT_MESSAGES:]
    return stream_reply(
        partial(_generate_reply, pool, openai, conversation_id, knowledge, messages)
    )


async def retry_reply(
    pool: asyncpg.Pool, openai: OpenAIService, conversation_id: UUID
) -> AsyncIterator[ReplyEvent]:
    """Answer the latest user message, which is already saved."""
    async with pool.acquire() as conn, conn.transaction():
        if not await conversation_model.claim_reply(conn, conversation_id):
            await _require_status(conn, conversation_id)
            raise AppError(409, "The agent is still answering.")
        messages = await message_model.list_messages(conn, conversation_id, CONTEXT_MESSAGES)
        if not _is_waiting_for_reply(messages):
            raise AppError(409, "There is no message to answer.")
        knowledge = await knowledge_model.get_knowledge(conn, conversation_id)
    return stream_reply(
        partial(_generate_reply, pool, openai, conversation_id, knowledge, messages)
    )


async def stop(pool: asyncpg.Pool, conversation_id: UUID) -> None:
    async with pool.acquire() as conn, conn.transaction():
        if await _require_status(conn, conversation_id, lock=True) == "active":
            await conversation_model.set_status(conn, conversation_id, "stopped")


async def _generate_reply(
    pool: asyncpg.Pool,
    openai: OpenAIService,
    conversation_id: UUID,
    knowledge: Knowledge,
    messages: list[Message],
    on_text: OnText,
) -> Reply:
    """Call OpenAI without holding a connection, then save the result in one transaction."""
    try:
        turn = await agent_service.next_turn(openai, knowledge, messages, on_text)
        async with pool.acquire() as conn, conn.transaction():
            reply = await message_model.add_reply(
                conn, conversation_id, turn.reply, _status_after(turn)
            )
            await knowledge_model.save_learning(conn, conversation_id, turn)
        return reply
    except BaseException as error:
        # Also covers cancelled requests, so the user can always retry straight away.
        async with pool.acquire() as conn:
            await conversation_model.release_reply(conn, conversation_id)
        if isinstance(error, OpenAIFailure):
            raise AppError(
                503, "The agent could not answer just now. Your message is saved."
            ) from error
        raise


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


def _is_waiting_for_reply(messages: list[Message]) -> bool:
    return bool(messages) and messages[-1].role == "user"
