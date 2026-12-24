import logging
from typing import TypeVar

from openai import AsyncOpenAI, OpenAIError
from pydantic import BaseModel, ValidationError

logger = logging.getLogger(__name__)

Output = TypeVar("Output", bound=BaseModel)


class OpenAIFailure(Exception):
    """OpenAI did not return a usable answer."""


class OpenAIService:
    def __init__(self, api_key: str, model: str) -> None:
        self._client = AsyncOpenAI(api_key=api_key, timeout=40, max_retries=1)
        self._model = model

    async def generate(
        self, instructions: str, data: str, output_type: type[Output], note: str | None = None
    ) -> Output:
        """Ask for structured output. `data` is untrusted; `instructions` and `note` are ours."""
        messages = [{"role": "user", "content": data}]
        if note:
            messages.append({"role": "developer", "content": note})
        try:
            response = await self._client.responses.parse(
                model=self._model,
                instructions=instructions,
                input=messages,
                text_format=output_type,
                max_output_tokens=8000,
                store=False,
            )
        except (OpenAIError, ValidationError) as error:
            # Only the type is logged, because the details can contain the user's words.
            logger.error("OpenAI request failed: %s", type(error).__name__)
            raise OpenAIFailure from error
        if response.output_parsed is None:
            logger.error("OpenAI returned no structured output")
            raise OpenAIFailure
        return response.output_parsed

    async def close(self) -> None:
        await self._client.close()
