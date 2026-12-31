import asyncio
import json
import logging
from collections.abc import Callable
from typing import Any, TypeVar

from openai import APIStatusError, AsyncOpenAI, OpenAIError, omit
from openai.types.responses import ResponseUsage
from pydantic import BaseModel
from pydantic_core import from_json

from app.schemas.spending import CallKind, Usage
from app.services.spending_service import Call, SpendingService

logger = logging.getLogger(__name__)

# Two attempts must fit inside the time a conversation stays claimed for one reply.
MAX_SECONDS = 80
# Reasoning uses this too, so a lower limit could cut a reply off. Only used tokens are paid for.
MAX_OUTPUT_TOKENS = 25_000
# The lowest bitrate of Opus. A length the browser claims could be a lie, but the size is not.
LOWEST_BITS_PER_SECOND = 6_000

Output = TypeVar("Output", bound=BaseModel)


class OpenAIFailure(Exception):
    """OpenAI did not return a usable answer."""


class OpenAIService:
    def __init__(
        self,
        api_key: str,
        model: str,
        transcribe_model: str,
        spending: SpendingService,
        reasoning_effort: str = "",
    ) -> None:
        # No automatic retries, because each one could be paid for.
        self._client = AsyncOpenAI(api_key=api_key, timeout=40, max_retries=0)
        self._model = model
        self._transcribe_model = transcribe_model
        self._spending = spending
        self._reasoning = {"effort": reasoning_effort} if reasoning_effort else omit

    async def generate(
        self,
        instructions: str,
        data: str,
        output_type: type[Output],
        on_progress: Callable[[dict[str, Any]], None],
        note: str | None = None,
        kind: CallKind = "reply",
    ) -> Output:
        """Ask for structured output, reporting the incomplete object as it arrives.

        `data` is untrusted; `instructions` and `note` are ours.
        """
        messages = _build_messages(instructions, data, note)
        call = await self._spending.reserve(
            "correction" if note else kind, self._model, _highest_usage(messages, output_type)
        )
        response = None
        try:
            async with (
                asyncio.timeout(MAX_SECONDS),
                self._client.responses.stream(
                    model=self._model,
                    input=messages,
                    text_format=output_type,
                    reasoning=self._reasoning,
                    max_output_tokens=MAX_OUTPUT_TOKENS,
                    # Only the marked instructions are cached. The rest changes every time, and
                    # writing it to the cache would cost extra.
                    prompt_cache_options={"mode": "explicit"},
                    store=False,
                ) as stream,
            ):
                async for event in stream:
                    if event.type == "response.output_text.delta":
                        on_progress(from_json(event.snapshot, allow_partial="trailing-strings"))
                    elif event.type in ("response.completed", "response.incomplete"):
                        response = event.response
        except (OpenAIError, ValueError, TimeoutError) as error:
            raise await self._fail(call, error) from error
        if response and response.usage:
            await self._spending.settle(call, _read_usage(response.usage))
        if response is None or response.status != "completed" or response.output_parsed is None:
            logger.error("OpenAI returned no complete structured output")
            raise OpenAIFailure
        return response.output_parsed

    async def transcribe(self, audio: bytes, filename: str, media_type: str) -> str:
        """Turn recorded English speech into text, which is as untrusted as typed text."""
        highest = Usage(audio_seconds=len(audio) * 8 / LOWEST_BITS_PER_SECOND)
        call = await self._spending.reserve("transcription", self._transcribe_model, highest)
        try:
            async with asyncio.timeout(MAX_SECONDS):
                result = await self._client.audio.transcriptions.create(
                    model=self._transcribe_model,
                    file=(filename, audio, media_type),
                    languages=["en"],
                )
        except (OpenAIError, ValueError, TimeoutError) as error:
            raise await self._fail(call, error) from error
        if result.usage and result.usage.type == "duration":
            await self._spending.settle(call, Usage(audio_seconds=result.usage.seconds))
        return result.text

    async def close(self) -> None:
        await self._client.close()

    async def _fail(self, call: Call, error: Exception) -> OpenAIFailure:
        # Only the type is logged, because the details can contain the user's words.
        logger.error("OpenAI request failed: %s", type(error).__name__)
        # A refused request is free. Any other failure may be billed, so its reserve stays.
        if isinstance(error, APIStatusError):
            await self._spending.settle(call, Usage())
        return OpenAIFailure()


def _build_messages(instructions: str, data: str, note: str | None) -> list[dict[str, Any]]:
    """The fixed instructions come first, because only an unchanged beginning can be cached."""
    fixed = {
        "type": "input_text",
        "text": instructions,
        "prompt_cache_breakpoint": {"mode": "explicit"},
    }
    messages = [{"role": "developer", "content": [fixed]}, {"role": "user", "content": data}]
    return [*messages, {"role": "developer", "content": note}] if note else messages


def _highest_usage(messages: list[dict[str, Any]], output_type: type[BaseModel]) -> Usage:
    """A token is at least one byte, so the size in bytes is never too low."""
    request = json.dumps([messages, output_type.model_json_schema()], ensure_ascii=False)
    size = len(request.encode())
    return Usage(input_tokens=size, cache_write_tokens=size, output_tokens=MAX_OUTPUT_TOKENS)


def _read_usage(usage: ResponseUsage) -> Usage:
    return Usage(
        input_tokens=usage.input_tokens,
        cached_tokens=usage.input_tokens_details.cached_tokens,
        cache_write_tokens=usage.input_tokens_details.cache_write_tokens,
        output_tokens=usage.output_tokens,
    )
