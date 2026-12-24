from collections.abc import AsyncIterator
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Query
from fastapi.responses import StreamingResponse

from app.routes.dependencies import OpenAI, Pool, limit_requests
from app.schemas.conversation import ConversationView, NewMessage, ReplyEvent
from app.schemas.knowledge import Knowledge
from app.services import conversation_service

router = APIRouter(prefix="/conversations")


def stream_events(events: AsyncIterator[ReplyEvent]) -> StreamingResponse:
    """Send one JSON object per line, as each event happens."""
    lines = (f"{event.model_dump_json()}\n" async for event in events)
    return StreamingResponse(lines, media_type="application/x-ndjson")


@router.post("", status_code=201, dependencies=[Depends(limit_requests)])
async def start_conversation(pool: Pool) -> ConversationView:
    return await conversation_service.start(pool)


@router.get("/{conversation_id}")
async def get_conversation(
    conversation_id: UUID, pool: Pool, before: Annotated[int | None, Query(ge=1, lt=2**63)] = None
) -> ConversationView:
    return await conversation_service.load(pool, conversation_id, before)


@router.get("/{conversation_id}/knowledge")
async def get_knowledge(conversation_id: UUID, pool: Pool) -> Knowledge:
    return await conversation_service.load_knowledge(pool, conversation_id)


@router.post("/{conversation_id}/messages", dependencies=[Depends(limit_requests)])
async def send_message(
    conversation_id: UUID, body: NewMessage, pool: Pool, openai: OpenAI
) -> StreamingResponse:
    events = await conversation_service.send_message(pool, openai, conversation_id, body.content)
    return stream_events(events)


@router.post("/{conversation_id}/reply", dependencies=[Depends(limit_requests)])
async def retry_reply(conversation_id: UUID, pool: Pool, openai: OpenAI) -> StreamingResponse:
    return stream_events(await conversation_service.retry_reply(pool, openai, conversation_id))


@router.post("/{conversation_id}/stop", status_code=204)
async def stop_conversation(conversation_id: UUID, pool: Pool) -> None:
    await conversation_service.stop(pool, conversation_id)
