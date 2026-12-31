import asyncio
import json
import logging

import httpx2
import pytest

from app.main import app
from app.services import password_service, rate_limit_service
from tests.conftest import FRONTEND_HEADERS, PASSWORD, new_browser, sign_up

LOGIN = {"email": "mock@example.com", "password": PASSWORD}
COOKIE = "rightco_refresh"


def refresh_cookie(browser) -> str:
    return next(c.value for c in browser.cookies.jar if c.name == COOKIE)


async def refresh_with(token: str):
    """Refresh from a browser that holds this exact token."""
    async with new_browser() as browser:
        return await browser.post("/api/auth/refresh", headers={"Cookie": f"{COOKIE}={token}"})


async def test_signup_logs_in_and_sets_a_protected_cookie(visitor, pool):
    response = await sign_up(visitor, "  Mock@Example.COM ")
    assert response.status_code == 201
    assert response.json()["user"]["email"] == "mock@example.com"
    assert "password" not in response.text
    assert response.headers["cache-control"] == "no-store"
    cookie = response.headers["set-cookie"].lower()
    for part in ("httponly", "secure", "samesite=lax", "path=/api/auth", "max-age=604800"):
        assert part in cookie
    assert refresh_cookie(visitor) not in response.text
    stored = await pool.fetchrow("select password_hash from users")
    assert stored["password_hash"].startswith("$argon2id$")
    token_hash = await pool.fetchval("select token_hash from refresh_tokens")
    assert refresh_cookie(visitor).encode() not in token_hash


async def test_an_email_can_only_be_used_once(client):
    response = await sign_up(client, "MOCK@example.com")
    assert response.status_code == 409
    assert "already exists" in response.json()["error"]


async def test_simultaneous_signups_create_one_account(visitor, pool):
    responses = await asyncio.gather(*[sign_up(visitor) for _ in range(3)])
    assert sorted(r.status_code for r in responses) == [201, 409, 409]
    assert await pool.fetchval("select count(*) from users") == 1


@pytest.mark.parametrize(
    ("change", "error"),
    [
        ({"password": "x" * 11}, "12 to 128"),
        ({"password": "x" * 129}, "12 to 128"),
        ({"password": "1Qaz2wsx3edc"}, "too common"),
        ({"email": "not-an-email"}, "valid email"),
        ({"name": "  "}, "your name"),
        ({"accepts_privacy": False}, "uses your data"),
    ],
)
async def test_invalid_signups_explain_what_to_fix(visitor, change, error):
    body = {"name": "Mock Person", **LOGIN, "accepts_privacy": True, **change}
    response = await visitor.post("/api/auth/signup", json=body)
    assert response.status_code == 422
    assert error in response.json()["error"]


async def test_login(client):
    async with new_browser() as other:
        response = await other.post("/api/auth/login", json={**LOGIN, "email": "MOCK@example.com"})
        assert response.status_code == 200
        assert response.json()["user"]["name"] == "Mock Person"


async def test_wrong_email_and_wrong_password_look_the_same(client, monkeypatch):
    checked = []
    matches = password_service._matches
    monkeypatch.setattr(
        password_service, "_matches", lambda h, p: checked.append(h) or matches(h, p)
    )
    wrong = "wrong horse battery staple"
    first = await client.post("/api/auth/login", json={**LOGIN, "password": wrong})
    second = await client.post("/api/auth/login", json={**LOGIN, "email": "nobody@example.com"})
    assert first.status_code == second.status_code == 401
    assert first.json() == second.json()
    # Both did one full Argon2id check with the same cost, so they take a similar time.
    costs = [password_hash.split("$")[:4] for password_hash in checked]
    assert len(costs) == 2 and costs[0] == costs[1]


async def test_passwords_and_tokens_are_never_logged(visitor, caplog):
    caplog.set_level(logging.DEBUG)
    response = await sign_up(visitor)
    await visitor.post("/api/auth/login", json={**LOGIN, "password": "wrong horse battery"})
    for secret in (PASSWORD, "wrong horse", refresh_cookie(visitor)):
        assert secret not in caplog.text
    assert response.json()["access_token"] not in caplog.text


async def test_refresh_rotates_the_token(client):
    old = refresh_cookie(client)
    response = await client.post("/api/auth/refresh")
    assert response.status_code == 200
    assert response.json()["user"]["email"] == "mock@example.com"
    assert refresh_cookie(client) != old
    assert (await client.post("/api/auth/refresh")).status_code == 200


async def test_two_tabs_can_refresh_together(client, pool):
    token = refresh_cookie(client)
    responses = await asyncio.gather(*[refresh_with(token) for _ in range(4)])
    assert [r.status_code for r in responses] == [200] * 4
    # Only one tab gets the next refresh token. The others share it through the cookie.
    assert sum("set-cookie" in r.headers for r in responses) == 1
    assert await pool.fetchval("select count(*) from refresh_tokens where used_at is null") == 1


async def test_reusing_an_old_token_revokes_only_that_login(client, pool):
    async with new_browser() as other_device:
        await other_device.post("/api/auth/login", json=LOGIN)
        old = refresh_cookie(client)
        await client.post("/api/auth/refresh")
        await pool.execute("update refresh_tokens set used_at = used_at - interval '11 seconds'")
        assert (await refresh_with(old)).status_code == 401
        assert (await client.post("/api/auth/refresh")).status_code == 401
        assert (await other_device.post("/api/auth/refresh")).status_code == 200


async def test_refresh_tokens_expire(client, pool):
    await pool.execute("update refresh_tokens set expires_at = now()")
    assert (await client.post("/api/auth/refresh")).status_code == 401


async def test_a_login_ends_after_thirty_days(client, pool):
    await pool.execute("update logins set created_at = now() - interval '29 days'")
    assert (await client.post("/api/auth/refresh")).status_code == 200
    left = await pool.fetchval(
        "select max(expires_at) - now() from refresh_tokens where used_at is null"
    )
    assert left.total_seconds() < 86400 + 5


@pytest.mark.parametrize("token", ["", "made-up"])
async def test_unknown_refresh_tokens_are_rejected(visitor, token):
    assert (await refresh_with(token)).status_code == 401
    assert (await visitor.post("/api/auth/refresh")).status_code == 401


async def test_logout_revokes_the_token_and_clears_the_cookie(client):
    token = refresh_cookie(client)
    response = await client.post("/api/auth/logout")
    assert response.status_code == 204
    assert "max-age=0" in response.headers["set-cookie"].lower()
    assert not list(client.cookies.jar)
    assert (await refresh_with(token)).status_code == 401
    assert (await client.post("/api/auth/logout")).status_code == 204


async def test_logout_of_all_devices(client, visitor):
    async with new_browser() as other_device, new_browser() as other_person:
        await other_device.post("/api/auth/login", json=LOGIN)
        await sign_up(other_person, "other@example.com")
        assert (await client.post("/api/auth/logout-all")).status_code == 204
        assert (await other_device.post("/api/auth/refresh")).status_code == 401
        assert (await other_person.post("/api/auth/refresh")).status_code == 200


async def test_logout_during_a_refresh_never_fails(client):
    token = refresh_cookie(client)
    headers = {"Cookie": f"{COOKIE}={token}"}
    async with new_browser() as tab, new_browser() as other_tab:
        refreshed, logged_out = await asyncio.gather(
            tab.post("/api/auth/refresh", headers=headers),
            other_tab.post("/api/auth/logout", headers=headers),
        )
    assert refreshed.status_code in (200, 401)
    assert logged_out.status_code == 204
    assert (await refresh_with(token)).status_code == 401


@pytest.mark.parametrize("path", ["signup", "login", "refresh", "logout", "logout-all"])
@pytest.mark.parametrize(
    "headers",
    [
        {"Origin": "https://evil.example"},
        {"Origin": "null"},
        {"Origin": ""},
        {"X-Requested-With": ""},
        {"X-Requested-With": "\u00e9"},
    ],
)
async def test_other_websites_cannot_use_the_cookie(client, path, headers):
    encoded = {name: value.encode() for name, value in headers.items()}
    response = await client.post(f"/api/auth/{path}", json=LOGIN, headers=encoded)
    assert response.status_code == 403
    assert "set-cookie" not in response.headers


@pytest.mark.parametrize(
    ("limit", "path"),
    [
        ("signup-ip", "signup"),
        ("signup-email", "signup"),
        ("login-ip", "login"),
        ("login-email-ip", "login"),
        ("login-email", "login"),
        ("refresh-ip", "refresh"),
        ("refresh-user", "refresh"),
        ("logout-ip", "logout"),
        ("changes-user", "logout-all"),
    ],
)
async def test_auth_rate_limits(client, pool, monkeypatch, limit, path):
    await pool.execute("delete from rate_limits")
    monkeypatch.setitem(rate_limit_service.LIMITS, limit, {60: 1})
    body = {"name": "Mock Person", **LOGIN, "accepts_privacy": True}
    assert (await client.post(f"/api/auth/{path}", json=body)).status_code != 429
    response = await client.post(f"/api/auth/{path}", json=body)
    assert response.status_code == 429
    assert "Too many attempts" in response.json()["error"]


async def test_a_stranger_cannot_lock_the_owner_out(client):
    def browser_at(ip: str) -> httpx2.AsyncClient:
        transport = httpx2.ASGITransport(app=app, client=(ip, 1))
        return httpx2.AsyncClient(
            transport=transport, base_url="https://test", headers=FRONTEND_HEADERS
        )

    async with browser_at("192.0.2.1") as stranger, browser_at("192.0.2.2") as owner:
        wrong = {**LOGIN, "password": "wrong"}
        codes = [
            (await stranger.post("/api/auth/login", json=wrong)).status_code for _ in range(12)
        ]
        assert codes == [401] * 10 + [429] * 2
        assert (await owner.post("/api/auth/login", json=LOGIN)).status_code == 200


@pytest.mark.parametrize("path", ["signup", "login"])
async def test_half_a_character_in_a_password_is_refused(visitor, path):
    body = {"name": "Mock Person", **LOGIN, "accepts_privacy": True, "password": "\ud800" * 14}
    response = await visitor.post(
        f"/api/auth/{path}",
        content=json.dumps(body),
        headers={"Content-Type": "application/json"},
    )
    assert response.status_code == 422
    assert "password" in response.json()["error"]


async def test_rate_limit_counters_hold_no_email(client, pool):
    keys = [row["client"] for row in await pool.fetch("select client from rate_limits")]
    assert any(key.startswith("signup-email:") for key in keys)
    assert not any("mock" in key for key in keys)


async def test_expired_logins_are_removed_at_the_next_login(client, pool):
    await pool.execute("update refresh_tokens set expires_at = now()")
    await client.post("/api/auth/login", json=LOGIN)
    assert await pool.fetchval("select count(*) from logins") == 1


async def test_sql_in_an_email_or_name_is_only_text(visitor, pool):
    attack = "x'); drop table users; --"
    body = {"name": attack, **LOGIN, "accepts_privacy": True}
    response = await visitor.post("/api/auth/signup", json=body)
    assert response.json()["user"]["name"] == attack
    assert await pool.fetchval("select count(*) from users") == 1
