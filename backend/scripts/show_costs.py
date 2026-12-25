"""Show what OpenAI has cost so far.

python -m scripts.show_costs
"""

import asyncio

from app.config import get_settings
from app.database import create_pool
from app.models import ai_call_model


async def main() -> None:
    settings = get_settings()
    async with await create_pool(settings.database_url.get_secret_value()) as pool:
        costs = await ai_call_model.get_costs(pool)
    average = costs.total / costs.messages if costs.messages else 0
    print(f"Today (UTC):         ${costs.today:.4f} of ${settings.daily_spend_limit_usd:.2f}")
    print(f"Total:               ${costs.total:.4f}")
    print(f"Average per message: ${average:.4f} ({costs.messages} messages, voice included)")


if __name__ == "__main__":
    asyncio.run(main())
