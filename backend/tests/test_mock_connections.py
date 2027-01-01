import json

import pytest

from app.schemas.interview import InterviewOutcome
from app.services.wording import find_wording_problem
from scripts import load_mock_connections, load_mock_people
from tests.conftest import new_browser

COUPLES = json.loads(load_mock_connections.COUPLES_FILE.read_text(encoding="utf-8"))


def test_the_texts_follow_the_rules_of_the_app():
    people = [couple[side] for couple in COUPLES for side in ("sender", "receiver")]
    assert len(set(people)) == len(people) == 20
    for couple in COUPLES:
        summaries = (couple["sender_summary"], couple["receiver_summary"])
        InterviewOutcome(
            alignment=couple["alignment"],
            founder_summary=summaries[0],
            candidate_summary=summaries[1],
        )
        brings = (couple["sender_brings"], couple["receiver_brings"])
        assert all(len(text) <= 200 for text in brings)
        assert find_wording_problem(couple["introduction"], *brings, *summaries) is None
        sides, hours, _ = zip(*couple["messages"], strict=True)
        assert list(hours) == sorted(hours, reverse=True)
        assert len(set(sides[len(sides) - couple["unread"] :])) <= 1


async def test_mock_cofounders_have_a_chat(visitor, pool, tmp_path):
    with pytest.raises(SystemExit):
        await load_mock_connections.load(pool)
    table = tmp_path / "table.txt"
    await load_mock_people.load(pool, table)
    rows = [line.rsplit(maxsplit=2) for line in table.read_text("utf-8").splitlines()[3:]]
    logins = {name.strip(): (email, password) for name, email, password in rows}
    count = await load_mock_connections.load(pool)
    assert count == await pool.fetchval("select count(*) from direct_messages")

    kwame = next(couple for couple in COUPLES if couple["sender"] == "Kwame Boateng")
    for side, unread in (("sender", 2), ("receiver", 0)):
        email, password = logins[kwame[side]]
        async with new_browser() as browser:
            login = {"email": email, "password": password}
            session = (await browser.post("/api/auth/login", json=login)).json()
            browser.headers["Authorization"] = f"Bearer {session['access_token']}"
            [chat] = (await browser.get("/api/chats")).json()
            assert chat["unread"] == unread
            url = f"/api/connections/{chat['connection_id']}/messages"
            messages = (await browser.get(url)).json()["messages"]
            assert [m["content"] for m in messages] == [m[2] for m in kwame["messages"]]
            assert [m["is_mine"] for m in messages] == [m[0] == side for m in kwame["messages"]]
            [connection] = (await browser.get("/api/cofounders")).json()["connections"]
            assert connection["person"]["name"] == "Founder A"
            assert connection["result"]["summary"].startswith("Founder A")
            first_names = {
                couple[s].split()[0] for couple in COUPLES for s in ("sender", "receiver")
            }
            assert not any(name in connection["result"]["summary"] for name in first_names)

    with pytest.raises(SystemExit):
        await load_mock_connections.load(pool)
    assert await pool.fetchval("select count(*) from connections") == len(COUPLES)
