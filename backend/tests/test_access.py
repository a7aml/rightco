import asyncio
import base64
import json
import re
from datetime import UTC, datetime, timedelta
from uuid import UUID, uuid4

import jwt
import pytest
from alembic import command
from alembic.config import Config
from pydantic import ValidationError

from app.config import Settings, get_settings
from app.main import app
from app.services import rate_limit_service, token_service
from tests.conftest import ALEMBIC_INI, TEST_DATABASE_URL, make_turn, new_browser, sign_up

USER = UUID(int=1)
SECRET = get_settings().jwt_secret.get_secret_value()

ID = str(uuid4())
PRIVATE = [
    ("GET", "/api/reports", None),
    ("POST", "/api/reports", {"category": "other", "details": "Hi"}),
    ("GET", "/api/admin/reports", None),
    ("GET", "/api/account/export", None),
    ("POST", "/api/account/delete", {"password": "x"}),
    ("GET", "/api/shared-profile", None),
    ("GET", "/api/chats", None),
    ("GET", "/api/cofounders", None),
    ("POST", "/api/cofounders/search", None),
    ("POST", "/api/connections", {"person_id": ID}),
    ("POST", "/api/conversations", None),
    ("GET", "/api/conversations", None),
    ("GET", "/api/conversations/current", None),
    ("GET", "/api/conversations/{id}", None),
    ("POST", "/api/conversations/{id}/messages", {"content": "Hi"}),
    ("POST", "/api/conversations/{id}/reply", None),
    ("POST", "/api/conversations/{id}/transcription", None),
    ("POST", "/api/conversations/{id}/stop", None),
    ("GET", "/api/conversations/{id}/profile", None),
    ("PATCH", "/api/conversations/{id}/profile/story", {"summary": "x"}),
    ("POST", "/api/conversations/{id}/profile/confirm", None),
    ("POST", "/api/conversations/{id}/profile/changes/1/undo", None),
    ("GET", "/api/cofounders/{id}", None),
    ("POST", "/api/connections/{id}/accept", None),
    ("POST", "/api/connections/{id}/sample-answer", None),
    ("GET", "/api/connections/{id}/sample-interview", None),
    ("POST", "/api/connections/{id}/decline", None),
    ("POST", "/api/connections/{id}/confirm", None),
    ("POST", "/api/connections/{id}/reject", None),
    ("POST", "/api/connections/{id}/end", None),
    ("PATCH", "/api/admin/reports/{id}", {"status": "solved", "answer": ""}),
    ("GET", "/api/connections/{id}/messages", None),
    ("POST", "/api/connections/{id}/messages/read", {"message_id": 1}),
    ("POST", "/api/connections/{id}/messages", {"content": "Hi"}),
]


def make_token(secret: str = SECRET, algorithm: str = "HS256", without: str = "", **changes) -> str:
    now = datetime.now(UTC)
    claims = {
        "sub": str(USER),
        "iat": now,
        "exp": now + timedelta(minutes=5),
        "iss": token_service.ISSUER,
        "aud": token_service.AUDIENCE,
        "jti": "1",
        **changes,
    }
    claims.pop(without, None)
    return jwt.encode(claims, secret, algorithm)


def unsigned_token() -> str:
    def encode(part: dict) -> str:
        return base64.urlsafe_b64encode(json.dumps(part).encode()).decode().rstrip("=")

    claims = jwt.decode(make_token(), options={"verify_signature": False})
    return f"{encode({'alg': 'none', 'typ': 'JWT'})}.{encode(claims)}."


def changed_token() -> str:
    header, _, signature = make_token().split(".")
    other = make_token(sub=str(UUID(int=2))).split(".")[1]
    return f"{header}.{other}.{signature}"


def test_a_valid_token_lasts_fifteen_minutes():
    token = token_service.create_access_token(USER)
    assert token_service.read_access_token(token) == USER
    claims = jwt.decode(token, options={"verify_signature": False})
    assert claims["exp"] - claims["iat"] == 900
    assert set(claims) == {"sub", "iat", "exp", "iss", "aud", "jti"}


PAST = datetime.now(UTC) - timedelta(seconds=1)
FUTURE = datetime.now(UTC) + timedelta(hours=1)


@pytest.mark.parametrize(
    "token",
    [
        "",
        "not-a-token",
        unsigned_token(),
        changed_token(),
        make_token(secret="another-secret-that-is-long-enough-to-use"),
        make_token(algorithm="HS384", secret=SECRET * 2),
        make_token(algorithm="HS512", secret=SECRET * 2),
        make_token(exp=PAST),
        make_token(iat=FUTURE),
        make_token(iss="someone-else"),
        make_token(aud="another-api"),
        make_token(sub="not-a-uuid"),
        *[make_token(without=claim) for claim in token_service.CLAIMS],
    ],
)
def test_bad_tokens_are_rejected(token):
    with pytest.raises(token_service.InvalidToken):
        token_service.read_access_token(token)


@pytest.mark.parametrize("secret", ["", "x" * 31])
def test_the_app_does_not_start_without_a_strong_secret(monkeypatch, secret):
    monkeypatch.setenv("JWT_SECRET", secret)
    with pytest.raises(ValidationError) as error:
        Settings(_env_file=None)
    assert "jwt_secret" in str(error.value)
    assert "x" * 31 not in str(error.value)


def test_the_cookie_must_be_secure_online(monkeypatch):
    monkeypatch.setenv("COOKIE_SECURE", "false")
    assert Settings(_env_file=None).cookie_secure is False
    monkeypatch.setenv("VERCEL", "1")
    with pytest.raises(ValidationError):
        Settings(_env_file=None)


@pytest.mark.parametrize(("method", "path", "body"), PRIVATE)
async def test_private_endpoints_need_a_token(client, method, path, body):
    url = path.format(id=ID)
    for header in ("", "Bearer ", f"Bearer {make_token(exp=PAST)}", f"Basic {make_token()}"):
        response = await client.request(method, url, json=body, headers={"Authorization": header})
        assert response.status_code == 401


def fill_path(path: str) -> str:
    path = path.replace("{topic}", "story").replace("{change_id}", "1")
    return re.sub(r"{\w+_id}", "{id}", path)


def test_every_endpoint_is_listed_here_or_is_public():
    """A new endpoint fails this test until someone decides whether it is private."""
    public = {f"/api/auth/{name}" for name in ("signup", "demo", "login", "refresh", "logout")}
    private = {("POST", "/api/auth/logout-all")} | {(method, path) for method, path, _ in PRIVATE}
    found = {
        (method.upper(), fill_path(path))
        for path, methods in app.openapi()["paths"].items()
        for method in methods
    }
    assert found == private | {("POST", path) for path in public}


async def test_logout_everywhere_needs_a_token(client):
    response = await client.post("/api/auth/logout-all", headers={"Authorization": ""})
    assert response.status_code == 401


@pytest.mark.parametrize(("method", "path", "body"), [p for p in PRIVATE if "{id}" in p[1]])
async def test_other_peoples_data_does_not_exist(client, openai, pool, method, path, body):
    conversation = (await client.post("/api/conversations")).json()["id"]
    await pool.execute("update conversations set status = 'completed', reply_started_at = null")
    async with new_browser() as stranger:
        await sign_up(stranger, "stranger@example.com")
        response = await stranger.request(method, path.format(id=conversation), json=body)
        missing = await stranger.request(method, path.format(id=ID), json=body)
    assert response.status_code == 404
    assert response.json() == missing.json()
    assert openai.calls == []
    row = await pool.fetchrow("select status, profile_confirmed_at from conversations")
    assert tuple(row) == ("completed", None)
    assert await pool.fetchval("select count(*) from messages") == 1


async def test_a_stranger_cannot_claim_a_waiting_reply(client, openai, pool):
    conversation = (await client.post("/api/conversations")).json()["id"]
    url = f"/api/conversations/{conversation}"
    await client.post(f"{url}/messages", json={"content": "Hi"})
    async with new_browser() as stranger:
        await sign_up(stranger, "stranger@example.com")
        assert (await stranger.post(f"{url}/reply")).status_code == 404
    openai.results = [make_turn()]
    assert (await client.post(f"{url}/reply")).status_code == 200


async def test_the_current_conversation_is_the_users_latest(client):
    url = "/api/conversations/current"
    assert (await client.get(url)).json() is None
    await client.post("/api/conversations")
    latest = (await client.post("/api/conversations")).json()["id"]
    assert (await client.get(url)).json()["id"] == latest
    async with new_browser() as stranger:
        await sign_up(stranger, "stranger@example.com")
        assert (await stranger.get(url)).json() is None


async def test_messages_are_limited_per_user(client, openai, monkeypatch):
    conversation = (await client.post("/api/conversations")).json()["id"]
    monkeypatch.setitem(rate_limit_service.LIMITS, "messages-user", {60: 2})
    openai.results = [make_turn(), make_turn()]
    url = f"/api/conversations/{conversation}/messages"
    codes = [(await client.post(url, json={"content": "Hi"})).status_code for _ in range(2)]
    assert codes == [200, 429]
    async with new_browser() as other:
        await sign_up(other, "other@example.com")
        assert (await other.post("/api/conversations")).status_code == 201


async def test_the_migration_never_deletes_a_conversation_with_words(pool):
    url = f"{TEST_DATABASE_URL}?search_path=rightco_test"
    config = Config(ALEMBIC_INI, attributes={"database_url": url})
    await asyncio.to_thread(command.downgrade, config, "0002")
    empty = await pool.fetchval("insert into conversations default values returning id")
    kept = await pool.fetchval("insert into conversations default values returning id")
    add = "insert into messages (conversation_id, role, content) values ($1, $2, 'x')"
    await pool.execute(add, empty, "agent")
    await pool.execute(add, kept, "user")
    with pytest.raises(Exception, match="user_id"):
        await asyncio.to_thread(command.upgrade, config, "head")
    assert await pool.fetchval("select count(*) from conversations") == 2
    await pool.execute("delete from conversations where id = $1", kept)
    await asyncio.to_thread(command.upgrade, config, "head")
    assert await pool.fetchval("select count(*) from conversations") == 0
