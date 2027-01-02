import hashlib
import hmac
import logging
from ipaddress import ip_address, ip_network
from uuid import UUID

import asyncpg

from app.config import get_settings
from app.errors import AppError
from app.models import rate_limit_model

logger = logging.getLogger(__name__)

MINUTE, HOUR, DAY = 60, 3600, 86400

# Name -> window in seconds -> requests allowed.
LIMITS = {
    "signup-ip": {HOUR: 5},
    "signup-email": {HOUR: 5},
    # Judges can share one network, so several people behind one address can all try it.
    "demo-ip": {DAY: 30},
    # Enough OpenAI calls for two full runs of the demo.
    "demo-ai-user": {DAY: 40},
    "login-ip": {15 * MINUTE: 20},
    "login-email-ip": {15 * MINUTE: 10},
    # Higher, so a stranger with one address cannot lock the owner out.
    "login-email": {15 * MINUTE: 50},
    "refresh-ip": {15 * MINUTE: 60},
    "refresh-user": {15 * MINUTE: 30},
    "logout-ip": {15 * MINUTE: 60},
    "messages-user": {MINUTE: 15, DAY: 100},
    "recordings-user": {MINUTE: 15, DAY: 100},
    "searches-user": {MINUTE: 3, DAY: 10},
    "confirmations-user": {MINUTE: 5, DAY: 30},
    "direct-messages-user": {MINUTE: 30, DAY: 1000},
    "changes-user": {MINUTE: 60},
    # An open chat asks for news up to 30 times a minute.
    "reads-user": {MINUTE: 300},
    "reports-user": {HOUR: 5, DAY: 20},
    "exports-user": {HOUR: 5},
    "deletions-user": {15 * MINUTE: 5},
}
TOO_MANY_ATTEMPTS = "Too many attempts. Please wait a few minutes and try again."
TOO_MANY_DEMOS = "This network has started too many demos today. Please try again tomorrow."
DEMO_IS_USED_UP = "This demo has reached its limit. Please start a new one."
TOO_MANY_MESSAGES = "You have sent too many messages. Please wait and try again."

Database = asyncpg.Pool | asyncpg.Connection


async def check_signup(pool: asyncpg.Pool, ip: str, email: str) -> None:
    await _check(pool, "signup-ip", _hide(_network(ip)), TOO_MANY_ATTEMPTS)
    await _check(pool, "signup-email", _hide(email), TOO_MANY_ATTEMPTS)


async def check_demo_start(pool: asyncpg.Pool, ip: str) -> None:
    await _check(pool, "demo-ip", _hide(_network(ip)), TOO_MANY_DEMOS)


async def check_demo_ai(pool: asyncpg.Pool, user_id: UUID) -> None:
    await _check(pool, "demo-ai-user", str(user_id), DEMO_IS_USED_UP)


async def check_login(pool: asyncpg.Pool, ip: str, email: str) -> None:
    await _check(pool, "login-ip", _hide(_network(ip)), TOO_MANY_ATTEMPTS)
    # Before the limit for the email, so refused attempts do not count against the owner.
    await _check(pool, "login-email-ip", _hide(f"{email} {_network(ip)}"), TOO_MANY_ATTEMPTS)
    await _check(pool, "login-email", _hide(email), TOO_MANY_ATTEMPTS)
    await rate_limit_model.delete_expired(pool)


async def check_refresh_ip(pool: asyncpg.Pool, ip: str) -> None:
    await _check(pool, "refresh-ip", _hide(_network(ip)), TOO_MANY_ATTEMPTS)


async def check_refresh_account(conn: asyncpg.Connection, user_id: UUID) -> None:
    await _check(conn, "refresh-user", str(user_id), TOO_MANY_ATTEMPTS)


async def check_logout(pool: asyncpg.Pool, ip: str) -> None:
    await _check(pool, "logout-ip", _hide(_network(ip)), TOO_MANY_ATTEMPTS)


async def check_messages(pool: asyncpg.Pool, user_id: UUID) -> None:
    await _check(
        pool,
        "messages-user",
        str(user_id),
        TOO_MANY_MESSAGES,
    )


async def check_direct_messages(pool: asyncpg.Pool, user_id: UUID) -> None:
    await _check(pool, "direct-messages-user", str(user_id), TOO_MANY_MESSAGES)


async def check_changes(pool: asyncpg.Pool, user_id: UUID) -> None:
    await _check(pool, "changes-user", str(user_id), TOO_MANY_ATTEMPTS)


async def check_reads(pool: asyncpg.Pool, user_id: UUID) -> None:
    await _check(pool, "reads-user", str(user_id), TOO_MANY_ATTEMPTS)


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
            logger.warning("Rate limit reached: %s", name)
            raise AppError(429, message)


def _network(ip: str) -> str:
    """One IPv6 user has a whole /64 network of addresses, so it counts as one."""
    try:
        address = ip_address(ip)
    except ValueError:
        return ip
    if address.version == 4:
        return ip
    # Some proxies write an IPv4 address in IPv6 form. Those would all share one network.
    if address.ipv4_mapped:
        return str(address.ipv4_mapped)
    return str(ip_network((int(address), 64), strict=False))


def _hide(who: str) -> str:
    """The counters outlive the request, so they never hold a readable email or IP address."""
    secret = get_settings().jwt_secret.get_secret_value().encode()
    return hmac.new(secret, who.encode(), hashlib.sha256).hexdigest()
