from typing import Annotated

import asyncpg
from fastapi import Depends, Request

from app.config import get_settings
from app.services.openai_service import OpenAIService
from app.services.rate_limit_service import check_rate_limit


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
