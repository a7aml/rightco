"""Let one account read and answer reports, or take that right away.

python -m scripts.make_admin someone@example.com
python -m scripts.make_admin someone@example.com --remove
"""

import argparse
import asyncio

import asyncpg

from app.config import get_settings
from app.database import create_pool


async def set_admin(pool: asyncpg.Pool, email: str, is_admin: bool) -> bool:
    """Return False when there is no such account."""
    changed = await pool.fetchval(
        "update users set is_admin = $2 where email = $1 returning true", email.lower(), is_admin
    )
    return bool(changed)


async def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("email")
    parser.add_argument("--remove", action="store_true")
    args = parser.parse_args()
    async with await create_pool(get_settings().database_url.get_secret_value()) as pool:
        if not await set_admin(pool, args.email, not args.remove):
            raise SystemExit("There is no account with this email.")
    print(
        "This account can no longer read reports."
        if args.remove
        else "This account can now read reports. Log out and in again to see the Reports page."
    )


if __name__ == "__main__":
    asyncio.run(main())
