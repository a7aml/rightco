from dataclasses import dataclass
from decimal import Decimal

from app.schemas.spending import Usage


@dataclass(frozen=True)
class TokenPrices:
    """US dollars for one million tokens."""

    input: Decimal
    cached: Decimal
    cache_write: Decimal
    output: Decimal


# From https://developers.openai.com/api/docs/pricing on 2026-12-25, standard tier.
TOKEN_PRICES = {
    "gpt-6-luna": TokenPrices(Decimal("0.10"), Decimal("0.01"), Decimal("0.125"), Decimal("0.50")),
    "gpt-6.1-terra": TokenPrices(Decimal("1"), Decimal("0.05"), Decimal("1.25"), Decimal("5")),
    "gpt-6.2-sol": TokenPrices(Decimal("2"), Decimal("0.10"), Decimal("2.50"), Decimal("10")),
}
AUDIO_PRICES_PER_MINUTE = {"gpt-transcribe": Decimal("0.0045")}


def cost_of(model: str, usage: Usage) -> Decimal:
    if model in AUDIO_PRICES_PER_MINUTE:
        return AUDIO_PRICES_PER_MINUTE[model] * Decimal(str(usage.audio_seconds)) / 60
    prices = TOKEN_PRICES[model]
    uncached = usage.input_tokens - usage.cached_tokens - usage.cache_write_tokens
    return (
        uncached * prices.input
        + usage.cached_tokens * prices.cached
        + usage.cache_write_tokens * prices.cache_write
        + usage.output_tokens * prices.output
    ) / 1_000_000
