import pytest

from app.services import direct_message_service, rate_limit_service
from tests.conftest import new_browser, sign_up


@pytest.fixture
async def chat(client, pool):
    """The user, their co-founder, and the address of their chat."""
    async with new_browser() as cofounder:
        await sign_up(cofounder, "cofounder@example.com")
        connection_id = await pool.fetchval(
            """
            insert into connections (sender_id, receiver_id, introduction, status)
            select a.id, b.id, 'Hello', 'accepted' from users a, users b
            where a.email = 'mock@example.com' and b.email = 'cofounder@example.com'
            returning id
            """
        )
        yield client, cofounder, f"/api/connections/{connection_id}/messages"


async def send(browser, url, text="Hi"):
    return await browser.post(url, json={"content": text})


async def test_both_cofounders_read_the_same_chat(chat, openai):
    user, cofounder, url = chat
    text = "<script>alert(1)</script> '; drop table users; --"
    assert (await send(user, url, text)).json()["is_mine"] is True
    assert (await send(cofounder, url, "Welcome")).status_code == 201
    for browser, mine in ((user, [True, False]), (cofounder, [False, True])):
        found = (await browser.get(url)).json()
        assert [m["content"] for m in found["messages"]] == [text, "Welcome"]
        assert [m["is_mine"] for m in found["messages"]] == mine
        assert found["has_more"] is False
    assert openai.calls == []


async def test_a_stranger_cannot_read_or_write(chat, pool):
    user, _, url = chat
    await send(user, url)
    async with new_browser() as stranger:
        await sign_up(stranger, "stranger@example.com")
        assert (await stranger.get(url)).status_code == 404
        assert (await send(stranger, url)).status_code == 404
    assert await pool.fetchval("select count(*) from direct_messages") == 1


@pytest.mark.parametrize(
    "status", ["pending", "interviewing", "interviewed", "declined", "rejected", "closed"]
)
async def test_only_cofounders_can_chat(chat, pool, status):
    user, cofounder, url = chat
    await pool.execute("update connections set status = $1", status)
    for browser in (user, cofounder):
        assert (await browser.get(url)).status_code == 404
        assert (await send(browser, url)).status_code == 404


async def test_older_messages_come_in_pages(chat, monkeypatch):
    user, _, url = chat
    monkeypatch.setattr(direct_message_service, "PAGE_SIZE", 2)
    for text in ("one", "two", "three"):
        await send(user, url, text)
    latest = (await user.get(url)).json()
    assert [m["content"] for m in latest["messages"]] == ["two", "three"]
    assert latest["has_more"] is True
    older = (await user.get(url, params={"before": latest["messages"][0]["id"]})).json()
    assert [m["content"] for m in older["messages"]] == ["one"]
    assert older["has_more"] is False


@pytest.mark.parametrize("text", ["", "   ", "x" * 4001, "a\x00b"])
async def test_invalid_messages_are_refused(chat, pool, text):
    user, _, url = chat
    assert (await send(user, url, text)).status_code == 422
    assert await pool.fetchval("select count(*) from direct_messages") == 0


async def test_messages_are_limited_per_user(chat, monkeypatch):
    user, cofounder, url = chat
    monkeypatch.setitem(rate_limit_service.LIMITS, "direct-messages-user", {60: 1})
    assert [(await send(user, url)).status_code for _ in range(2)] == [201, 429]
    assert (await send(cofounder, url)).status_code == 201


async def chats(browser) -> list[dict]:
    return (await browser.get("/api/chats")).json()


async def test_the_list_shows_the_last_message_and_what_is_unread(chat):
    user, cofounder, url = chat
    [row] = await chats(user)
    assert (row["last_message"], row["unread"]) == (None, 0)
    assert set(row["person"]) == {"id", "name", "is_mock", "experience"}

    await send(user, url, "Hi")
    last = (await send(user, url, "Are you there?")).json()
    mine, theirs = (await chats(user))[0], (await chats(cofounder))[0]
    assert (mine["unread"], theirs["unread"]) == (0, 2)
    assert mine["last_message"] == last
    assert theirs["last_message"] == {**last, "is_mine": False}

    assert (await cofounder.post(f"{url}/read", json={"message_id": last["id"]})).status_code == 204
    await cofounder.post(f"{url}/read", json={"message_id": 1})
    assert (await chats(cofounder))[0]["unread"] == 0
    await send(user, url, "Hello?")
    assert (await chats(cofounder))[0]["unread"] == 1


async def test_a_third_person_sees_no_chat_and_cannot_mark_it_read(chat, pool):
    user, cofounder, url = chat
    await send(user, url)
    async with new_browser() as stranger:
        await sign_up(stranger, "stranger@example.com")
        assert await chats(stranger) == []
        response = await stranger.post(f"{url}/read", json={"message_id": 1})
        assert response.status_code == 404
    assert (await chats(cofounder))[0]["unread"] == 1


async def test_only_accepted_connections_are_listed(chat, pool):
    user, _, _ = chat
    await pool.execute("update connections set status = 'interviewed'")
    assert await chats(user) == []


@pytest.mark.parametrize("message_id", [0, -1, 2**63, "x"])
async def test_invalid_read_marks_are_refused(chat, message_id):
    user, _, url = chat
    response = await user.post(f"{url}/read", json={"message_id": message_id})
    assert response.status_code == 422
