import logging
from dataclasses import dataclass
from datetime import timedelta
from uuid import UUID

import asyncpg

from app.config import get_settings
from app.errors import AppError
from app.models import login_model, user_model
from app.schemas.auth import LoginRequest, Session, SignupRequest, User
from app.services import password_service, rate_limit_service, token_service

logger = logging.getLogger(__name__)

REFRESH_LIFETIME = timedelta(days=7)
# However often it is refreshed, a login ends after this.
LOGIN_LIFETIME = timedelta(days=30)
# Two tabs can send the same token at the same moment. Later than this, it is a stolen one.
REUSE_GRACE = timedelta(seconds=10)
LOG_IN_AGAIN = "Please log in again."


@dataclass(frozen=True)
class Tokens:
    session: Session
    # None when another tab has just received the new one.
    refresh_token: str | None


async def sign_up(pool: asyncpg.Pool, request: SignupRequest, ip: str) -> Tokens:
    await rate_limit_service.check_signup(pool, ip, request.email)
    password = request.password.get_secret_value()
    if password_service.is_common(password):
        raise AppError(422, "This password is too common. Please choose another one.")
    password_hash = await password_service.hash_password(password)
    async with pool.acquire() as conn, conn.transaction():
        user_id = await user_model.create_user(conn, request.name, request.email, password_hash)
        if user_id is None:
            raise AppError(409, "An account with this email already exists. Please log in.")
        return await _start_login(conn, User(id=user_id, name=request.name, email=request.email))


async def log_in(pool: asyncpg.Pool, request: LoginRequest, ip: str) -> Tokens:
    await rate_limit_service.check_login(pool, ip, request.email)
    async with pool.acquire() as conn:
        found = await user_model.find_by_email(conn, request.email)
    user, password_hash = found or (None, None)
    matches = await password_service.verify_password(
        request.password.get_secret_value(), password_hash
    )
    if user is None or not matches:
        logger.warning("Login refused for user %s", user.id if user else "unknown")
        raise AppError(401, "The email or password is wrong.")
    async with pool.acquire() as conn, conn.transaction():
        await login_model.delete_expired_logins(conn, user.id)
        return await _start_login(conn, user)


async def refresh(pool: asyncpg.Pool, refresh_token: str | None, ip: str) -> Tokens:
    await rate_limit_service.check_refresh_ip(pool, ip)
    if not refresh_token:
        raise AppError(401, LOG_IN_AGAIN)
    async with pool.acquire() as conn, conn.transaction():
        tokens = await _rotate(conn, token_service.hash_refresh_token(refresh_token))
    # Raised after the transaction, because an error inside it would undo a revoked login.
    if tokens is None:
        raise AppError(401, LOG_IN_AGAIN)
    return tokens


async def log_out(pool: asyncpg.Pool, refresh_token: str | None, ip: str) -> None:
    await rate_limit_service.check_logout(pool, ip)
    if refresh_token:
        async with pool.acquire() as conn:
            await login_model.delete_login_of_token(
                conn, token_service.hash_refresh_token(refresh_token)
            )


async def log_out_everywhere(pool: asyncpg.Pool, user_id: UUID) -> None:
    async with pool.acquire() as conn:
        await login_model.delete_all_logins(conn, user_id)


async def _rotate(conn: asyncpg.Connection, token_hash: bytes) -> Tokens | None:
    """Swap the token for a new one. Return None when the user has to log in again."""
    found = await login_model.lock_login(conn, token_hash)
    if found is None:
        return None
    login_id, user = found
    await rate_limit_service.check_refresh_account(conn, user.id)
    # Read after the lock, so a rotation in another tab is already visible.
    expired, used_ago = await login_model.get_token_state(conn, token_hash)
    if expired:
        return None
    if used_ago is None:
        await login_model.mark_used(conn, token_hash)
        return await _issue_tokens(conn, login_id, user)
    if used_ago <= REUSE_GRACE:
        return Tokens(_create_session(user), refresh_token=None)
    logger.warning("Old refresh token reused, so a login of user %s was ended", user.id)
    await login_model.delete_login(conn, login_id)
    return None


async def _start_login(conn: asyncpg.Connection, user: User) -> Tokens:
    return await _issue_tokens(conn, await login_model.create_login(conn, user.id), user)


async def _issue_tokens(conn: asyncpg.Connection, login_id: UUID, user: User) -> Tokens:
    refresh_token = token_service.create_refresh_token()
    token_hash = token_service.hash_refresh_token(refresh_token)
    await login_model.add_token(conn, login_id, token_hash, REFRESH_LIFETIME, LOGIN_LIFETIME)
    return Tokens(_create_session(user), refresh_token)


def _create_session(user: User) -> Session:
    return Session(
        access_token=token_service.create_access_token(user.id),
        user=user,
        test_mode=get_settings().mock_ai,
    )
