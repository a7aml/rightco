from decimal import Decimal

import asyncpg

from app.schemas.spending import CallKind, Costs, Usage

# Any fixed number works, as long as nothing else uses it.
SPENDING_LOCK = 4_001

TODAY = "created_at >= date_trunc('day', now(), 'UTC')"


async def reserve(
    conn: asyncpg.Connection, kind: CallKind, model: str, cost: Decimal, daily_limit: Decimal
) -> int | None:
    """Record a call at its highest cost, or return None if that could pass today's limit.

    Needs a transaction, so that simultaneous calls take turns.
    """
    await conn.execute("select pg_advisory_xact_lock($1)", SPENDING_LOCK)
    return await conn.fetchval(
        f"""
        insert into ai_calls (kind, model, cost_usd)
        select $1, $2, $3
        where (select coalesce(sum(cost_usd), 0) from ai_calls where {TODAY}) + $3 <= $4
        returning id
        """,
        kind,
        model,
        cost,
        daily_limit,
    )


async def save_usage(conn: asyncpg.Connection, call_id: int, usage: Usage, cost: Decimal) -> None:
    await conn.execute(
        """
        update ai_calls set input_tokens = $2, cached_tokens = $3, cache_write_tokens = $4,
            output_tokens = $5, audio_seconds = $6, cost_usd = $7
        where id = $1
        """,
        call_id,
        usage.input_tokens,
        usage.cached_tokens,
        usage.cache_write_tokens,
        usage.output_tokens,
        usage.audio_seconds,
        cost,
    )


async def get_costs(conn: asyncpg.Connection) -> Costs:
    row = await conn.fetchrow(
        f"""
        select coalesce(sum(cost_usd) filter (where {TODAY}), 0) as today,
            coalesce(sum(cost_usd), 0) as total,
            count(*) filter (where kind = 'reply') as messages
        from ai_calls
        """
    )
    return Costs(**row)
