from typing import Annotated
from uuid import UUID

import asyncpg
from fastapi import Depends, Request

from app.config import get_settings
from app.errors import AppError
from app.models import user_model
from app.services import rate_limit_service, token_service
from app.services.openai_service import OpenAIService

# Browsers only let our own pages add this header, so a forged form cannot send it.
CSRF_HEADER = "x-requested-with"
CSRF_VALUE = "rightco"


def get_pool(request: Request) -> asyncpg.Pool:
    return request.app.state.pool


def get_client_ip(request: Request) -> str:
    client = request.client.host if request.client else "unknown"
    # Only Vercel's proxy sets this header reliably. Anywhere else, a caller could fake it.
    if get_settings().vercel:
        return request.headers.get("x-real-ip", client)
    return client


def get_user_id(request: Request) -> UUID:
    scheme, _, token = request.headers.get("authorization", "").partition(" ")
    try:
        if scheme.lower() != "bearer":
            raise token_service.InvalidToken
        return token_service.read_access_token(token)
    except token_service.InvalidToken as error:
        raise AppError(401, "Please log in to continue.") from error


def require_our_frontend(request: Request) -> None:
    """Protect the endpoints that use the cookie from requests made by other websites."""
    is_our_origin = request.headers.get("origin") in get_settings().allowed_origins
    if not is_our_origin or request.headers.get(CSRF_HEADER) != CSRF_VALUE:
        raise AppError(403, "This request is not allowed.")


Pool = Annotated[asyncpg.Pool, Depends(get_pool)]
ClientIp = Annotated[str, Depends(get_client_ip)]
UserId = Annotated[UUID, Depends(get_user_id)]


async def get_openai(request: Request, user_id: UserId, pool: Pool) -> OpenAIService:
    """A visitor of the demo has a limit for every kind of call, and a reserved budget."""
    if not await user_model.is_demo(pool, user_id):
        return request.app.state.openai
    await rate_limit_service.check_demo_ai(pool, user_id)
    return request.app.state.demo_openai


OpenAI = Annotated[OpenAIService, Depends(get_openai)]


async def require_admin(user_id: UserId, pool: Pool) -> None:
    """Asked on every request, so taking the right away works at once."""
    if not await user_model.is_admin(pool, user_id):
        raise AppError(404, "We could not find this page.")


async def limit_messages(user_id: UserId, pool: Pool) -> None:
    await rate_limit_service.check_messages(pool, user_id)


async def limit_recordings(user_id: UserId, pool: Pool) -> None:
    await rate_limit_service.check_recordings(pool, user_id)


async def limit_searches(user_id: UserId, pool: Pool) -> None:
    await rate_limit_service.check_searches(pool, user_id)


async def limit_confirmations(user_id: UserId, pool: Pool) -> None:
    await rate_limit_service.check_confirmations(pool, user_id)


async def limit_changes(user_id: UserId, pool: Pool) -> None:
    await rate_limit_service.check_changes(pool, user_id)


async def limit_reads(request: Request, user_id: UserId, pool: Pool) -> None:
    """Every other method has a limit of its own."""
    if request.method == "GET":
        await rate_limit_service.check_reads(pool, user_id)


async def limit_direct_messages(user_id: UserId, pool: Pool) -> None:
    await rate_limit_service.check_direct_messages(pool, user_id)


async def limit_reports(user_id: UserId, pool: Pool) -> None:
    await rate_limit_service.check_reports(pool, user_id)


async def limit_exports(user_id: UserId, pool: Pool) -> None:
    await rate_limit_service.check_exports(pool, user_id)


async def limit_deletions(user_id: UserId, pool: Pool) -> None:
    await rate_limit_service.check_deletions(pool, user_id)
