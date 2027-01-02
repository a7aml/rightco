from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from decimal import Decimal

import asyncpg
from fastapi import Depends, FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException

from app.config import Settings, get_settings
from app.database import create_pool
from app.errors import AppError
from app.middleware import SecurityMiddleware
from app.routes import (
    account_routes,
    auth_routes,
    cofounder_routes,
    conversation_routes,
    direct_message_routes,
    profile_routes,
    report_routes,
)
from app.routes.dependencies import limit_reads
from app.services.mock_openai_service import MockOpenAIService
from app.services.openai_service import OpenAIService
from app.services.spending_service import SpendingService

INVALID_REQUEST = "That request is not valid."
FIELD_ERRORS = {
    "name": "Please enter your name, up to 100 characters.",
    "email": "Please enter a valid email address.",
    "password": "Please use a password of 12 to 128 characters.",
    "accepts_privacy": "Please read and accept how Right.co uses your data.",
}


def create_openai(
    settings: Settings, pool: asyncpg.Pool, daily_limit: Decimal
) -> OpenAIService | MockOpenAIService:
    if settings.mock_ai:
        return MockOpenAIService()
    return OpenAIService(
        settings.openai_api_key.get_secret_value(),
        settings.openai_model,
        settings.openai_transcribe_model,
        SpendingService(pool, daily_limit),
        settings.openai_reasoning_effort,
    )


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    settings = get_settings()
    app.state.pool = await create_pool(settings.database_url.get_secret_value())
    limit = settings.daily_spend_limit_usd
    # Everyone shares one daily total, but only the demo may spend the last part of it.
    app.state.openai = create_openai(settings, app.state.pool, limit - settings.demo_reserved_usd)
    app.state.demo_openai = create_openai(settings, app.state.pool, limit)
    yield
    await app.state.openai.close()
    await app.state.demo_openai.close()
    await app.state.pool.close()


# Without an openapi_url there are no public API docs either.
app = FastAPI(title="Right.co", lifespan=lifespan, openapi_url=None)
app.add_middleware(SecurityMiddleware)
app.include_router(auth_routes.router, prefix="/api")
for routes in (
    conversation_routes,
    profile_routes,
    cofounder_routes,
    direct_message_routes,
    report_routes,
    account_routes,
):
    app.include_router(routes.router, prefix="/api", dependencies=[Depends(limit_reads)])


@app.exception_handler(AppError)
async def handle_app_error(_: Request, error: AppError) -> JSONResponse:
    return JSONResponse({"error": error.message}, status_code=error.status_code)


@app.exception_handler(HTTPException)
async def handle_http_error(_: Request, error: HTTPException) -> JSONResponse:
    return JSONResponse({"error": error.detail}, error.status_code, error.headers)


@app.exception_handler(asyncpg.ForeignKeyViolationError)
async def handle_deleted_account(_: Request, __: Exception) -> JSONResponse:
    """An access token outlives a deleted account by a few minutes, but can save nothing."""
    return JSONResponse({"error": "Please log in to continue."}, status_code=401)


@app.exception_handler(RequestValidationError)
async def handle_invalid_request(_: Request, error: RequestValidationError) -> JSONResponse:
    fields = [detail["loc"][-1] for detail in error.errors()]
    message = next((FIELD_ERRORS[f] for f in fields if f in FIELD_ERRORS), INVALID_REQUEST)
    return JSONResponse({"error": message}, status_code=422)
