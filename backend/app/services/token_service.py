import hashlib
import secrets
from datetime import UTC, datetime, timedelta
from uuid import UUID, uuid4

import jwt

from app.config import get_settings

ACCESS_LIFETIME = timedelta(minutes=15)
ALGORITHM = "HS256"
ISSUER = "rightco"
AUDIENCE = "rightco-api"
CLAIMS = ["sub", "iat", "exp", "iss", "aud", "jti"]


class InvalidToken(Exception):
    """The access token is missing, expired, changed or not ours."""


def create_access_token(user_id: UUID) -> str:
    now = datetime.now(UTC)
    claims = {
        "sub": str(user_id),
        "iat": now,
        "exp": now + ACCESS_LIFETIME,
        "iss": ISSUER,
        "aud": AUDIENCE,
        "jti": str(uuid4()),
    }
    return jwt.encode(claims, get_settings().jwt_secret.get_secret_value(), ALGORITHM)


def read_access_token(token: str) -> UUID:
    try:
        claims = jwt.decode(
            token,
            get_settings().jwt_secret.get_secret_value(),
            # Fixed here, so a token can never choose its own algorithm.
            algorithms=[ALGORITHM],
            issuer=ISSUER,
            audience=AUDIENCE,
            options={"require": CLAIMS},
        )
        return UUID(claims["sub"])
    except (jwt.InvalidTokenError, ValueError) as error:
        raise InvalidToken from error


def create_refresh_token() -> str:
    return secrets.token_urlsafe(32)


def hash_refresh_token(token: str) -> bytes:
    # A fast hash is enough, because the token is long and random, unlike a password.
    return hashlib.sha256(token.encode()).digest()
