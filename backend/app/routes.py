from typing import Annotated
from uuid import UUID

import asyncpg
from fastapi import APIRouter, Depends, Query, Request

from app.config import get_settings
from app.models import ConversationView, Knowledge, NewMessage, Reply
from app.services import conversation
from app.services.openai_service import OpenAIService
from app.services.rate_limit import check_rate_limit

router = APIRouter(prefix="/conversations")


def get_pool(request: Request) -> asyncpg.Pool:
    return request.app.state.pool


def get_openai(request: Request) -> OpenAIService:
    return request.app.state.openai


Pool = Annotated[asyncpg.Pool, Depends(get_pool)]
OpenAI = Annotated[OpenAIService, Depends(get_openai)]


async def limit_requests(request: Request, pool: Pool) -> None:
    client = request.client.host if request.client else "unknown"
    # Only Vercel's proxy sets this header reliably. Anywhere else, a caller could fake it.
    if get_settings().vercel:
        client = request.headers.get("x-real-ip", client)
    await check_rate_limit(pool, client)


@router.post("", status_code=201, dependencies=[Depends(limit_requests)])
async def start_conversation(pool: Pool) -> ConversationView:
    return await conversation.start(pool)


@router.get("/{conversation_id}")
async def get_conversation(
    conversation_id: UUID, pool: Pool, before: Annotated[int | None, Query(ge=1, lt=2**63)] = None
) -> ConversationView:
    return await conversation.load(pool, conversation_id, before)


@router.get("/{conversation_id}/knowledge")
async def get_knowledge(conversation_id: UUID, pool: Pool) -> Knowledge:
    return await conversation.load_knowledge(pool, conversation_id)


@router.post("/{conversation_id}/messages", dependencies=[Depends(limit_requests)])
async def send_message(
    conversation_id: UUID, body: NewMessage, pool: Pool, openai: OpenAI
) -> Reply:
    return await conversation.send_message(pool, openai, conversation_id, body.content)


@router.post("/{conversation_id}/reply", dependencies=[Depends(limit_requests)])
async def retry_reply(conversation_id: UUID, pool: Pool, openai: OpenAI) -> Reply:
    return await conversation.reply(pool, openai, conversation_id)


@router.post("/{conversation_id}/stop", status_code=204)
async def stop_conversation(conversation_id: UUID, pool: Pool) -> None:
    await conversation.stop(pool, conversation_id)
