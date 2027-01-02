from decimal import Decimal
from typing import Literal

from pydantic import BaseModel

# A correction is the second attempt at an answer that broke the agent's rules.
CallKind = Literal["reply", "correction", "transcription", "search", "share", "check"]


class Usage(BaseModel):
    """What OpenAI charges for. Cached and cache write tokens are part of the input tokens,
    and reasoning tokens are part of the output tokens."""

    input_tokens: int = 0
    cached_tokens: int = 0
    cache_write_tokens: int = 0
    output_tokens: int = 0
    audio_seconds: float = 0


class Costs(BaseModel):
    today: Decimal
    total: Decimal
    messages: int
