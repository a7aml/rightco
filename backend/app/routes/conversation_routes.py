from collections.abc import AsyncIterator
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Header, Query, Request
from fastapi.responses import StreamingResponse

from app.routes.dependencies import (
    OpenAI,
    Pool,
    UserId,
    limit_changes,
    limit_messages,
    limit_recordings,
)
from app.schemas.conversation import ChatList, ConversationView, NewMessage, ReplyEvent
from app.services import conversation_service, voice_service

router = APIRouter(prefix="/conversations")


def stream_events(events: AsyncIterator[ReplyEvent]) -> StreamingResponse:
    """Send one JSON object per line, as each event happens."""
    lines = (f"{event.model_dump_json()}\n" async for event in events)
    return StreamingResponse(lines, media_type="application/x-ndjson")


@router.post("", status_code=201, dependencies=[Depends(limit_messages)])
async def start_conversation(
    pool: Pool, user_id: UserId, start_over: bool = False
) -> ConversationView:
    return await conversation_service.start(pool, user_id, start_over)


@router.get("")
async def list_chats(pool: Pool, user_id: UserId, before: UUID | None = None) -> ChatList:
    return await conversation_service.list_chats(pool, user_id, before)


@router.get("/current")
async def get_current_conversation(pool: Pool, user_id: UserId) -> ConversationView | None:
    return await conversation_service.load_latest(pool, user_id)


@router.get("/{conversation_id}")
async def get_conversation(
    conversation_id: UUID,
    pool: Pool,
    user_id: UserId,
    before: Annotated[int | None, Query(ge=1, lt=2**63)] = None,
) -> ConversationView:
    return await conversation_service.load(pool, conversation_id, user_id, before)


@router.post("/{conversation_id}/messages", dependencies=[Depends(limit_messages)])
async def send_message(
    conversation_id: UUID, body: NewMessage, pool: Pool, openai: OpenAI, user_id: UserId
) -> StreamingResponse:
    events = await conversation_service.send_message(
        pool, openai, conversation_id, user_id, body.content
    )
    return stream_events(events)


@router.post("/{conversation_id}/reply", dependencies=[Depends(limit_messages)])
async def retry_reply(
    conversation_id: UUID, pool: Pool, openai: OpenAI, user_id: UserId
) -> StreamingResponse:
    events = await conversation_service.retry_reply(pool, openai, conversation_id, user_id)
    return stream_events(events)


@router.post("/{conversation_id}/transcription", dependencies=[Depends(limit_recordings)])
async def transcribe_recording(
    conversation_id: UUID,
    request: Request,
    pool: Pool,
    openai: OpenAI,
    user_id: UserId,
    content_type: Annotated[str, Header()] = "",
) -> NewMessage:
    return await voice_service.transcribe(
        pool, openai, conversation_id, user_id, content_type, request.stream()
    )


@router.post("/{conversation_id}/stop", status_code=204, dependencies=[Depends(limit_changes)])
async def stop_conversation(conversation_id: UUID, pool: Pool, user_id: UserId) -> None:
    await conversation_service.stop(pool, conversation_id, user_id)
