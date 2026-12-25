from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.config import get_settings
from app.database import create_pool
from app.errors import AppError
from app.routes import conversation_routes, profile_routes
from app.services.openai_service import OpenAIService


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    settings = get_settings()
    app.state.pool = await create_pool(settings.database_url.get_secret_value())
    app.state.openai = OpenAIService(
        settings.openai_api_key.get_secret_value(),
        settings.openai_model,
        settings.openai_reasoning_effort,
    )
    yield
    await app.state.openai.close()
    await app.state.pool.close()


app = FastAPI(title="Rightco", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=get_settings().allowed_origins,
    allow_methods=["GET", "POST", "PATCH"],
    allow_headers=["Content-Type"],
)
app.include_router(conversation_routes.router)
app.include_router(profile_routes.router)


@app.exception_handler(AppError)
async def handle_app_error(_: Request, error: AppError) -> JSONResponse:
    return JSONResponse({"error": error.message}, status_code=error.status_code)


@app.exception_handler(RequestValidationError)
async def handle_invalid_request(_: Request, __: RequestValidationError) -> JSONResponse:
    return JSONResponse({"error": "That request is not valid."}, status_code=422)
