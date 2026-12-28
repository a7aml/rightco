import hashlib
import hmac
from uuid import UUID

import asyncpg

from app.config import get_settings
from app.errors import AppError
from app.models import rate_limit_model

MINUTE, HOUR, DAY = 60, 3600, 86400

# Name -> window in seconds -> requests allowed.
LIMITS = {
    "signup-ip": {HOUR: 5},
    "signup-email": {HOUR: 5},
    "login-ip": {15 * MINUTE: 20},
    "login-email": {15 * MINUTE: 10},
    "refresh-ip": {15 * MINUTE: 60},
    "refresh-user": {15 * MINUTE: 30},
    "messages-user": {MINUTE: 15, DAY: 100},
    "recordings-user": {MINUTE: 15, DAY: 100},
    "searches-user": {MINUTE: 3, DAY: 10},
    "confirmations-user": {MINUTE: 5, DAY: 30},
    "direct-messages-user": {MINUTE: 30, DAY: 1000},
    "reports-user": {HOUR: 5, DAY: 20},
    "exports-user": {HOUR: 5},
    "deletions-user": {15 * MINUTE: 5},
}
TOO_MANY_ATTEMPTS = "Too many attempts. Please wait a few minutes and try again."
TOO_MANY_MESSAGES = "You have sent too many messages. Please wait and try again."

Database = asyncpg.Pool | asyncpg.Connection


async def check_signup(pool: asyncpg.Pool, ip: str, email: str) -> None:
    await _check(pool, "signup-ip", ip, TOO_MANY_ATTEMPTS)
    await _check(pool, "signup-email", _hide(email), TOO_MANY_ATTEMPTS)


async def check_login(pool: asyncpg.Pool, ip: str, email: str) -> None:
    await _check(pool, "login-ip", ip, TOO_MANY_ATTEMPTS)
    await _check(pool, "login-email", _hide(email), TOO_MANY_ATTEMPTS)


async def check_refresh_ip(pool: asyncpg.Pool, ip: str) -> None:
    await _check(pool, "refresh-ip", ip, TOO_MANY_ATTEMPTS)


async def check_refresh_account(conn: asyncpg.Connection, user_id: UUID) -> None:
    await _check(conn, "refresh-user", str(user_id), TOO_MANY_ATTEMPTS)


async def check_messages(pool: asyncpg.Pool, user_id: UUID) -> None:
    await _check(
        pool,
        "messages-user",
        str(user_id),
        TOO_MANY_MESSAGES,
    )


async def check_direct_messages(pool: asyncpg.Pool, user_id: UUID) -> None:
    await _check(pool, "direct-messages-user", str(user_id), TOO_MANY_MESSAGES)


async def check_recordings(pool: asyncpg.Pool, user_id: UUID) -> None:
    await _check(
        pool,
        "recordings-user",
        str(user_id),
        "You have sent too many recordings. Please wait and try again.",
    )


async def check_confirmations(pool: asyncpg.Pool, user_id: UUID) -> None:
    await _check(pool, "confirmations-user", str(user_id), TOO_MANY_ATTEMPTS)


async def check_searches(pool: asyncpg.Pool, user_id: UUID) -> None:
    await _check(
        pool,
        "searches-user",
        str(user_id),
        "You have searched too many times. Please wait and try again.",
    )


async def check_reports(pool: asyncpg.Pool, user_id: UUID) -> None:
    await _check(pool, "reports-user", str(user_id), TOO_MANY_MESSAGES)


async def check_exports(pool: asyncpg.Pool, user_id: UUID) -> None:
    await _check(pool, "exports-user", str(user_id), TOO_MANY_ATTEMPTS)


async def check_deletions(pool: asyncpg.Pool, user_id: UUID) -> None:
    await _check(pool, "deletions-user", str(user_id), TOO_MANY_ATTEMPTS)


async def _check(database: Database, name: str, who: str, message: str) -> None:
    for window_seconds, limit in LIMITS[name].items():
        count = await rate_limit_model.count_request(database, f"{name}:{who}", window_seconds)
        if count > limit:
            raise AppError(429, message)


def _hide(email: str) -> str:
    """The counters outlive the request, so they never hold a readable email."""
    secret = get_settings().jwt_secret.get_secret_value().encode()
    return hmac.new(secret, email.encode(), hashlib.sha256).hexdigest()
