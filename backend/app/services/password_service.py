import asyncio
import secrets
from concurrent.futures import ThreadPoolExecutor
from functools import lru_cache
from pathlib import Path

from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError

COMMON_PASSWORDS = Path(__file__).parent.parent / "data" / "common_passwords.txt"

# The library's default is Argon2id with 64 MB per hash, so only a few may run at once.
_hasher = PasswordHasher()
_workers = ThreadPoolExecutor(max_workers=2)
_unknown_user_hash = _hasher.hash(secrets.token_hex())


async def hash_password(password: str) -> str:
    return await asyncio.get_running_loop().run_in_executor(_workers, _hasher.hash, password)


async def verify_password(password: str, password_hash: str | None) -> bool:
    """Without a hash, do the same work anyway, so timing does not reveal who has an account."""
    stored = password_hash or _unknown_user_hash
    matches = await asyncio.get_running_loop().run_in_executor(_workers, _matches, stored, password)
    return matches and password_hash is not None


def is_common(password: str) -> bool:
    return password.lower() in _common_passwords()


def _matches(password_hash: str, password: str) -> bool:
    try:
        return _hasher.verify(password_hash, password)
    except (VerificationError, InvalidHashError):
        return False


@lru_cache
def _common_passwords() -> frozenset[str]:
    return frozenset(COMMON_PASSWORDS.read_text(encoding="utf-8").splitlines())
