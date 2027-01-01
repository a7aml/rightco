from dataclasses import dataclass
from decimal import Decimal

import asyncpg

from app.errors import AppError
from app.models import ai_call_model
from app.schemas.spending import CallKind, Usage
from app.services.prices import cost_of


@dataclass(frozen=True)
class Call:
    id: int
    model: str


class SpendingService:
    """Records what each OpenAI call costs, and refuses calls that could pass the daily limit."""

    def __init__(self, pool: asyncpg.Pool, daily_limit: Decimal) -> None:
        self._pool = pool
        self._daily_limit = daily_limit

    async def reserve(self, kind: CallKind, model: str, highest: Usage) -> Call:
        """Count the highest possible cost before calling, so the limit cannot be passed."""
        cost = cost_of(model, highest)
        async with self._pool.acquire() as conn, conn.transaction():
            call_id = await ai_call_model.reserve(conn, kind, model, cost, self._daily_limit)
        if call_id is None:
            raise AppError(503, "Right.co has reached its limit for today. Please try again later.")
        return Call(call_id, model)

    async def settle(self, call: Call, usage: Usage) -> None:
        """Replace the reserved cost with the real one."""
        async with self._pool.acquire() as conn:
            await ai_call_model.save_usage(conn, call.id, usage, cost_of(call.model, usage))
