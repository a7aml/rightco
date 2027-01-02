from collections.abc import AsyncIterator, Awaitable, Callable
from functools import partial
from uuid import UUID

import asyncpg

from app.errors import AppError
from app.models import (
    cofounder_model,
    conversation_model,
    interview_model,
    knowledge_model,
    message_model,
    profile_change_model,
    profile_model,
    user_model,
)
from app.schemas.agent import AgentTurn
from app.schemas.conversation import (
    ChatList,
    ConversationView,
    Message,
    Reply,
    ReplyEvent,
    Status,
)
from app.schemas.knowledge import Knowledge, Topic
from app.services import agent_service, demo_answers, interview_service, learning_service
from app.services.openai_service import OpenAIFailure, OpenAIService
from app.services.prompt import GREETING, GREETING_TOPIC, RETURN_GREETING
from app.services.reply_stream import Answer, OnText, stream_reply

PAGE_SIZE = 50
CHATS_PAGE_SIZE = 20
# Older messages reach the agent through what it has already learned.
CONTEXT_MESSAGES = 20
# Writes the next reply of whichever agent leads this conversation.
Answerer = Callable[[OpenAIService, list[Message], OnText], Awaitable[Answer]]
STILL_ANSWERING = "Right.co AI is still answering."
NOT_FOUND = "We could not find this conversation."


async def start(pool: asyncpg.Pool, user_id: UUID, start_over: bool) -> ConversationView:
    """Start a chat that keeps the profile, or a first interview again about a new idea.

    Without starting over, a latest chat without an answer is used again.
    """
    async with pool.acquire() as conn, conn.transaction():
        # Two clicks at once must not copy the same chat twice.
        await user_model.lock_user(conn, user_id)
        conversation_id = await conversation_model.find_latest(conn, user_id)
        if conversation_id and start_over:
            await _require_not_answering(conn, conversation_id, user_id)
            await cofounder_model.replace_suggestions(conn, user_id, [])
        if conversation_id is None or start_over:
            conversation_id = await _create_first_chat(conn, user_id)
        elif await message_model.has_user_message(conn, conversation_id):
            conversation_id = await _continue_in_new_chat(conn, conversation_id, user_id)
    return await load(pool, conversation_id, user_id, None)


async def _create_first_chat(conn: asyncpg.Connection, user_id: UUID) -> UUID:
    conversation_id = await conversation_model.create_conversation(conn, user_id)
    await knowledge_model.create_topics(conn, conversation_id, GREETING_TOPIC)
    await message_model.add_message(conn, conversation_id, "agent", GREETING)
    return conversation_id


async def _continue_in_new_chat(conn: asyncpg.Connection, old_id: UUID, user_id: UUID) -> UUID:
    status = await _require_not_answering(conn, old_id, user_id)
    new_id = await conversation_model.create_conversation(conn, user_id)
    await knowledge_model.copy_knowledge(conn, old_id, new_id)
    await profile_model.move_confirmation(conn, old_id, new_id)
    if status == "completed":
        await conversation_model.set_status(conn, new_id, status)
    await message_model.add_message(conn, new_id, "agent", RETURN_GREETING)
    return new_id


async def _require_not_answering(
    conn: asyncpg.Connection, conversation_id: UUID, user_id: UUID
) -> Status:
    status = await require_status(conn, conversation_id, user_id, lock=True)
    if await conversation_model.is_answering(conn, conversation_id):
        raise AppError(409, STILL_ANSWERING)
    return status


async def list_chats(pool: asyncpg.Pool, user_id: UUID, before: UUID | None) -> ChatList:
    async with pool.acquire() as conn:
        chats = await conversation_model.list_chats(conn, user_id, CHATS_PAGE_SIZE + 1, before)
    return ChatList(chats=chats[:CHATS_PAGE_SIZE], has_more=len(chats) > CHATS_PAGE_SIZE)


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
        await _add_changes(conn, messages, status)
        if status == "active" and before is None and await user_model.is_demo(conn, user_id):
            await _suggest_answer(conn, conversation_id, messages)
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
        await require_open(conn, conversation_id, user_id, lock=True)
        history = await message_model.list_messages(conn, conversation_id, CONTEXT_MESSAGES)
        if _is_waiting_for_reply(history):
            raise AppError(409, "Your last message has not been answered yet.")
        is_demo = await user_model.is_demo(conn, user_id)
        answer = await _choose_answerer(conn, conversation_id, is_demo)
        message = await message_model.add_user_message(conn, conversation_id, content)
    messages = [*history, message][-CONTEXT_MESSAGES:]
    return stream_reply(
        partial(_generate_reply, pool, openai, conversation_id, answer, messages, is_demo)
    )


async def retry_reply(
    pool: asyncpg.Pool, openai: OpenAIService, conversation_id: UUID, user_id: UUID
) -> AsyncIterator[ReplyEvent]:
    """Answer the latest user message, which is already saved."""
    async with pool.acquire() as conn, conn.transaction():
        await require_open(conn, conversation_id, user_id, lock=True)
        if not await conversation_model.claim_reply(conn, conversation_id):
            raise AppError(409, STILL_ANSWERING)
        messages = await message_model.list_messages(conn, conversation_id, CONTEXT_MESSAGES)
        if not _is_waiting_for_reply(messages):
            raise AppError(409, "There is no message to answer.")
        is_demo = await user_model.is_demo(conn, user_id)
        answer = await _choose_answerer(conn, conversation_id, is_demo)
    return stream_reply(
        partial(_generate_reply, pool, openai, conversation_id, answer, messages, is_demo)
    )


async def stop(pool: asyncpg.Pool, conversation_id: UUID, user_id: UUID) -> None:
    async with pool.acquire() as conn, conn.transaction():
        if await require_status(conn, conversation_id, user_id, lock=True) == "active":
            await conversation_model.set_status(conn, conversation_id, "stopped")


async def _choose_answerer(
    conn: asyncpg.Connection, conversation_id: UUID, is_demo: bool
) -> Answerer:
    interview = await interview_model.get_interview(conn, conversation_id)
    if interview is None:
        knowledge = await knowledge_model.get_knowledge(conn, conversation_id)
        return partial(_answer_profile_chat, conversation_id, knowledge, is_demo)
    if not interview.is_open:
        raise AppError(409, "This request is closed, so the interview has ended.")
    return partial(interview_service.answer, interview)


async def _answer_profile_chat(
    conversation_id: UUID,
    knowledge: Knowledge,
    is_demo: bool,
    openai: OpenAIService,
    messages: list[Message],
    on_text: OnText,
) -> Answer:
    turn = await agent_service.next_turn(openai, knowledge, messages, on_text, is_demo)
    if turn.is_urgent:
        # Nothing is saved to the profile, whatever the model returned.
        status = "stopped" if turn.user_wants_to_stop else "active"
        return Answer(turn.reply, status, handover=turn.handover)
    save = partial(
        learning_service.save, conversation_id=conversation_id, known=knowledge, turn=turn
    )
    return Answer(turn.reply, _status_after(turn), save, turn.handover, turn.asked_topic)


async def _generate_reply(
    pool: asyncpg.Pool,
    openai: OpenAIService,
    conversation_id: UUID,
    answer: Answerer,
    messages: list[Message],
    is_demo: bool,
    on_text: OnText,
) -> Reply:
    """Call OpenAI without holding a connection, then save the result in one transaction."""
    try:
        result = await answer(openai, messages, on_text)
        async with pool.acquire() as conn, conn.transaction():
            reply = await message_model.add_reply(
                conn,
                conversation_id,
                result.reply,
                result.status,
                result.handover,
                result.asked_topic,
            )
            await result.save(conn, reply.message.id)
            await _add_changes(conn, [reply.message], reply.status)
            if is_demo and reply.status == "active":
                await _suggest_answer(conn, conversation_id, [*messages, reply.message])
        return reply
    except BaseException as error:
        # Also covers cancelled requests, so the user can always retry straight away.
        async with pool.acquire() as conn:
            await conversation_model.release_reply(conn, conversation_id)
        if isinstance(error, OpenAIFailure):
            raise AppError(
                503, "Right.co AI could not answer just now. Your message is saved."
            ) from error
        raise


async def _add_changes(conn: asyncpg.Connection, messages: list[Message], status: Status) -> None:
    """The real need is a secret until the profile is finished, and so are its changes."""
    changes = await profile_change_model.list_changes(conn, [m.id for m in messages])
    for message in messages:
        message.changes = [
            change
            for change in changes[message.id]
            if status == "completed" or change.topic != Topic.REAL_NEED
        ]


async def _suggest_answer(
    conn: asyncpg.Connection, conversation_id: UUID, messages: list[Message]
) -> None:
    """Put a ready answer on the last question. Maya is never the one who is interviewed."""
    if messages and not await conversation_model.is_interview(conn, conversation_id):
        messages[-1].suggested_answer = demo_answers.suggest(messages)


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


async def require_open(
    conn: asyncpg.Connection, conversation_id: UUID, user_id: UUID, lock: bool = False
) -> Status:
    """For anything that changes a conversation, because replaced and finished ones may not."""
    status = await require_status(conn, conversation_id, user_id, lock)
    if await conversation_model.is_closed(conn, conversation_id):
        raise AppError(409, "This conversation is closed, so you can only read it.")
    return status


def _is_waiting_for_reply(messages: list[Message]) -> bool:
    return bool(messages) and messages[-1].role == "user"
