from collections.abc import AsyncIterator, Awaitable, Callable
from functools import partial
from uuid import UUID

import asyncpg

from app.errors import AppError
from app.models import conversation_model, interview_model, knowledge_model, message_model
from app.schemas.agent import AgentTurn
from app.schemas.conversation import ConversationView, Message, Reply, ReplyEvent, Status
from app.schemas.knowledge import Knowledge
from app.services import agent_service, interview_service
from app.services.openai_service import OpenAIFailure, OpenAIService
from app.services.prompt import GREETING, GREETING_TOPIC
from app.services.reply_stream import Answer, OnText, stream_reply

PAGE_SIZE = 50
# Older messages reach the agent through what it has already learned.
CONTEXT_MESSAGES = 20
# Writes the next reply of whichever agent leads this conversation.
Answerer = Callable[[OpenAIService, list[Message], OnText], Awaitable[Answer]]
NOT_FOUND = "We could not find this conversation."


async def start(pool: asyncpg.Pool, user_id: UUID) -> ConversationView:
    async with pool.acquire() as conn, conn.transaction():
        conversation_id = await conversation_model.create_conversation(conn, user_id)
        await knowledge_model.create_topics(conn, conversation_id, GREETING_TOPIC)
        greeting = await message_model.add_message(conn, conversation_id, "agent", GREETING)
    return ConversationView(
        id=str(conversation_id), status="active", messages=[greeting], has_more=False
    )


async def load_latest(pool: asyncpg.Pool, user_id: UUID) -> ConversationView | None:
    async with pool.acquire() as conn:
        conversation_id = await conversation_model.find_latest(conn, user_id)
    return await load(pool, conversation_id, user_id, None) if conversation_id else None


async def load(
    pool: asyncpg.Pool, conversation_id: UUID, user_id: UUID, before: int | None
) -> ConversationView:
    async with pool.acquire() as conn:
        status = await require_status(conn, conversation_id, user_id)
        messages = await message_model.list_messages(conn, conversation_id, PAGE_SIZE + 1, before)
    return ConversationView(
        id=str(conversation_id),
        status=status,
        messages=messages[-PAGE_SIZE:],
        has_more=len(messages) > PAGE_SIZE,
    )


async def send_message(
    pool: asyncpg.Pool, openai: OpenAIService, conversation_id: UUID, user_id: UUID, content: str
) -> AsyncIterator[ReplyEvent]:
    """Save the message before calling OpenAI, so a failure never loses it."""
    async with pool.acquire() as conn, conn.transaction():
        status = await require_status(conn, conversation_id, user_id, lock=True)
        if status == "completed":
            raise AppError(409, "This conversation is finished.")
        history = await message_model.list_messages(conn, conversation_id, CONTEXT_MESSAGES)
        if _is_waiting_for_reply(history):
            raise AppError(409, "Your last message has not been answered yet.")
        answer = await _choose_answerer(conn, conversation_id)
        message = await message_model.add_user_message(conn, conversation_id, content)
    messages = [*history, message][-CONTEXT_MESSAGES:]
    return stream_reply(partial(_generate_reply, pool, openai, conversation_id, answer, messages))


async def retry_reply(
    pool: asyncpg.Pool, openai: OpenAIService, conversation_id: UUID, user_id: UUID
) -> AsyncIterator[ReplyEvent]:
    """Answer the latest user message, which is already saved."""
    async with pool.acquire() as conn, conn.transaction():
        if not await conversation_model.claim_reply(conn, conversation_id, user_id):
            await require_status(conn, conversation_id, user_id)
            raise AppError(409, "The agent is still answering.")
        messages = await message_model.list_messages(conn, conversation_id, CONTEXT_MESSAGES)
        if not _is_waiting_for_reply(messages):
            raise AppError(409, "There is no message to answer.")
        answer = await _choose_answerer(conn, conversation_id)
    return stream_reply(partial(_generate_reply, pool, openai, conversation_id, answer, messages))


async def stop(pool: asyncpg.Pool, conversation_id: UUID, user_id: UUID) -> None:
    async with pool.acquire() as conn, conn.transaction():
        if await require_status(conn, conversation_id, user_id, lock=True) == "active":
            await conversation_model.set_status(conn, conversation_id, "stopped")


async def _choose_answerer(conn: asyncpg.Connection, conversation_id: UUID) -> Answerer:
    interview = await interview_model.get_interview(conn, conversation_id)
    if interview is None:
        knowledge = await knowledge_model.get_knowledge(conn, conversation_id)
        return partial(_answer_profile_chat, conversation_id, knowledge)
    if not interview.is_open:
        raise AppError(409, "This request is closed, so the interview has ended.")
    return partial(interview_service.answer, interview)


async def _answer_profile_chat(
    conversation_id: UUID,
    knowledge: Knowledge,
    openai: OpenAIService,
    messages: list[Message],
    on_text: OnText,
) -> Answer:
    turn = await agent_service.next_turn(openai, knowledge, messages, on_text)
    save = partial(knowledge_model.save_learning, conversation_id=conversation_id, turn=turn)
    return Answer(turn.reply, _status_after(turn), save)


async def _generate_reply(
    pool: asyncpg.Pool,
    openai: OpenAIService,
    conversation_id: UUID,
    answer: Answerer,
    messages: list[Message],
    on_text: OnText,
) -> Reply:
    """Call OpenAI without holding a connection, then save the result in one transaction."""
    try:
        result = await answer(openai, messages, on_text)
        async with pool.acquire() as conn, conn.transaction():
            reply = await message_model.add_reply(
                conn, conversation_id, result.reply, result.status
            )
            await result.save(conn)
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


async def require_status(
    conn: asyncpg.Connection, conversation_id: UUID, user_id: UUID, lock: bool = False
) -> Status:
    """Someone else's conversation looks exactly like one that does not exist."""
    status = await conversation_model.get_status(conn, conversation_id, user_id, lock)
    if status is None:
        raise AppError(404, NOT_FOUND)
    return status


def _is_waiting_for_reply(messages: list[Message]) -> bool:
    return bool(messages) and messages[-1].role == "user"
