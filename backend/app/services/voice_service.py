from collections.abc import AsyncIterable
from uuid import UUID

import asyncpg
from pydantic import ValidationError

from app.errors import AppError
from app.schemas.conversation import NewMessage
from app.services.conversation_service import require_status
from app.services.openai_service import OpenAIFailure, OpenAIService

# Two minutes at the highest bitrate browsers normally use, and below Vercel's body limit.
MAX_AUDIO_BYTES = 2_500_000
# What browsers record, and the file extension OpenAI recognises it by.
EXTENSIONS = {"audio/webm": "webm", "audio/mp4": "mp4", "audio/ogg": "ogg"}


async def transcribe(
    pool: asyncpg.Pool,
    openai: OpenAIService,
    conversation_id: UUID,
    user_id: UUID,
    content_type: str,
    chunks: AsyncIterable[bytes],
) -> NewMessage:
    """Turn a recording into a message the user can send. The recording is never stored."""
    async with pool.acquire() as conn:
        status = await require_status(conn, conversation_id, user_id)
    if status == "completed":
        raise AppError(409, "This conversation is finished.")
    media_type = content_type.partition(";")[0].strip().lower()
    if media_type not in EXTENSIONS:
        raise AppError(415, "We cannot read this type of recording.")
    audio = await _read(chunks)
    try:
        text = await openai.transcribe(audio, f"voice.{EXTENSIONS[media_type]}", media_type)
        return NewMessage(content=text)
    except OpenAIFailure as error:
        raise AppError(503, "We could not understand the recording. Please try again.") from error
    except ValidationError as error:
        raise AppError(422, "We did not catch that. Please try again.") from error


async def _read(chunks: AsyncIterable[bytes]) -> bytes:
    """Stop at the limit, so a huge upload never fills the memory."""
    audio = bytearray()
    async for chunk in chunks:
        audio += chunk
        if len(audio) > MAX_AUDIO_BYTES:
            raise AppError(413, "That recording is too long. Please keep it under two minutes.")
    if not audio:
        raise AppError(422, "The recording is empty. Please try again.")
    return bytes(audio)
