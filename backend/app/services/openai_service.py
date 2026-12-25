import asyncio
import logging
from collections.abc import Callable
from typing import Any, TypeVar

from openai import AsyncOpenAI, OpenAIError, omit
from pydantic import BaseModel
from pydantic_core import from_json

logger = logging.getLogger(__name__)

# Two attempts must fit inside the time a conversation stays claimed for one reply.
MAX_SECONDS = 80

Output = TypeVar("Output", bound=BaseModel)


class OpenAIFailure(Exception):
    """OpenAI did not return a usable answer."""


class OpenAIService:
    def __init__(
        self, api_key: str, model: str, transcribe_model: str, reasoning_effort: str = ""
    ) -> None:
        self._client = AsyncOpenAI(api_key=api_key, timeout=40, max_retries=1)
        self._model = model
        self._transcribe_model = transcribe_model
        self._reasoning = {"effort": reasoning_effort} if reasoning_effort else omit

    async def generate(
        self,
        instructions: str,
        data: str,
        output_type: type[Output],
        on_progress: Callable[[dict[str, Any]], None],
        note: str | None = None,
    ) -> Output:
        """Ask for structured output, reporting the incomplete object as it arrives.

        `data` is untrusted; `instructions` and `note` are ours.
        """
        messages = [{"role": "user", "content": data}]
        if note:
            messages.append({"role": "developer", "content": note})
        output = None
        try:
            async with (
                asyncio.timeout(MAX_SECONDS),
                self._client.responses.stream(
                    model=self._model,
                    instructions=instructions,
                    input=messages,
                    text_format=output_type,
                    reasoning=self._reasoning,
                    max_output_tokens=8000,
                    store=False,
                ) as stream,
            ):
                async for event in stream:
                    if event.type == "response.output_text.delta":
                        on_progress(from_json(event.snapshot, allow_partial="trailing-strings"))
                    elif event.type == "response.completed":
                        output = event.response.output_parsed
        except (OpenAIError, ValueError, TimeoutError) as error:
            # Only the type is logged, because the details can contain the user's words.
            logger.error("OpenAI request failed: %s", type(error).__name__)
            raise OpenAIFailure from error
        if output is None:
            logger.error("OpenAI returned no structured output")
            raise OpenAIFailure
        return output

    async def transcribe(self, audio: bytes, filename: str, media_type: str) -> str:
        """Turn recorded English speech into text, which is as untrusted as typed text."""
        try:
            async with asyncio.timeout(MAX_SECONDS):
                result = await self._client.audio.transcriptions.create(
                    model=self._transcribe_model,
                    file=(filename, audio, media_type),
                    languages=["en"],
                )
        except (OpenAIError, ValueError, TimeoutError) as error:
            logger.error("OpenAI transcription failed: %s", type(error).__name__)
            raise OpenAIFailure from error
        return result.text

    async def close(self) -> None:
        await self._client.close()
