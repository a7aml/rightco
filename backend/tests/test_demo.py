from decimal import Decimal

import pytest

from app.config import Settings, get_settings
from app.schemas.conversation import Message
from app.schemas.knowledge import Contradiction, Knowledge
from app.services import agent_service, demo_answers, demo_service, rate_limit_service, wording
from app.services.demo_answers import FIRST, GOALS, NEED, REAL_TIME, STORY, TIME
from app.services.openai_service import OpenAIFailure
from app.services.prompt import DEMO_INSTRUCTIONS, INSTRUCTIONS
from tests.conftest import make_topics, make_turn, new_browser
from tests.test_cofounders import connect, connections, make_matches, people  # noqa: F401
from tests.test_sample_people import WRITTEN

CLASH = {"first_statement": "Full-time.", "second_statement": "A 40-hour job."}


async def start_demo(browser) -> dict:
    response = await browser.post("/api/auth/demo")
    assert response.status_code == 201
    browser.headers["Authorization"] = f"Bearer {response.json()['access_token']}"
    return response.json()


async def say(browser, chat: str, text: str) -> str:
    response = await browser.post(f"/api/conversations/{chat}/messages", json={"content": text})
    assert response.status_code == 200, response.text
    return response.text


async def test_every_demo_starts_empty_and_apart(visitor):
    first = await start_demo(visitor)
    assert (first["user"]["name"], first["user"]["is_demo"]) == ("Maya", True)
    async with new_browser() as other:
        second = await start_demo(other)
        assert second["user"]["id"] != first["user"]["id"]
        for browser in (visitor, other):
            found = (await browser.get("/api/cofounders")).json()
            assert found == {"suggestions": [], "connections": []}
            assert (await browser.get("/api/chats")).json() == []


async def test_a_demo_needs_our_frontend_and_has_a_limit(visitor, monkeypatch):
    response = await visitor.post("/api/auth/demo", headers={"Origin": "https://evil.example"})
    assert response.status_code == 403
    monkeypatch.setitem(rate_limit_service.LIMITS, "demo-ip", {60: 1})
    await start_demo(visitor)
    assert (await visitor.post("/api/auth/demo")).status_code == 429


async def test_a_refresh_continues_the_same_demo(visitor):
    started = await start_demo(visitor)
    again = (await visitor.post("/api/auth/refresh")).json()
    assert again["user"] == started["user"]


async def test_old_demos_are_deleted_and_real_accounts_stay(client, pool):
    async with new_browser() as browser:
        old = (await start_demo(browser))["user"]["id"]
    await pool.execute("update users set created_at = now() - interval '8 days'")
    await start_demo(client)
    assert not await pool.fetchval("select exists (select 1 from users where id = $1)", old)
    assert await pool.fetchval("select count(*) from users where not is_demo") == 1


async def test_the_budget_of_one_demo_covers_every_openai_call(visitor, openai, monkeypatch):
    monkeypatch.setitem(rate_limit_service.LIMITS, "demo-ai-user", {60: 1})
    await start_demo(visitor)
    chat = (await visitor.post("/api/conversations")).json()["id"]
    openai.results = [make_turn()]
    await say(visitor, chat, FIRST)
    assert (await visitor.post("/api/cofounders/search")).status_code == 429
    url = f"/api/conversations/{chat}/messages"
    assert (await visitor.post(url, json={"content": "Hi"})).status_code == 429
    assert len(openai.calls) == 1


@pytest.mark.parametrize(("limit", "accounts"), [("2", "1"), ("0.30", "0.15"), ("0", "0")])
def test_the_demo_has_a_reserve_but_never_takes_everything(monkeypatch, limit, accounts):
    monkeypatch.setenv("DAILY_SPEND_LIMIT_USD", limit)
    monkeypatch.setenv("DEMO_RESERVED_USD", "1")
    assert Settings(_env_file=None).account_spend_limit_usd == Decimal(accounts)


async def test_maya_has_an_answer_for_every_question(visitor, openai):
    await start_demo(visitor)
    view = (await visitor.post("/api/conversations")).json()
    chat = view["id"]
    assert view["messages"][-1]["suggested_answer"] == FIRST
    steps = [
        (make_turn(asked_topic="story"), STORY),
        (make_turn(asked_topic="time_commitment"), TIME),
        (
            make_turn(
                asked_topic="time_commitment", next_move="challenge", new_contradictions=[CLASH]
            ),
            REAL_TIME,
        ),
    ]
    answer = FIRST
    for turn, expected in steps:
        openai.results = [turn]
        await say(visitor, chat, answer)
        # Also after a refresh.
        answer = (await visitor.get("/api/conversations/current")).json()["messages"][-1][
            "suggested_answer"
        ]
        assert answer == expected
    assert '"questions_left": 3' in openai.calls[-1]["data"]
    assert openai.calls[-1]["instructions"] == DEMO_INSTRUCTIONS


async def test_only_a_demo_gets_ready_answers(client, openai):
    view = (await client.post("/api/conversations")).json()
    assert view["messages"][-1]["suggested_answer"] is None
    openai.results = [make_turn()]
    assert '"suggested_answer":null' in await say(client, view["id"], "Hi")
    assert openai.calls[0]["instructions"] == INSTRUCTIONS
    assert "questions_left" not in openai.calls[0]["data"]


def test_five_questions_about_anything_never_leave_the_visitor_without_an_answer():
    for topic in ("story", "money_and_equity", None):
        messages = [Message(id=0, role="agent", content="Hi")]
        given = []
        for number in range(6):
            given.append(demo_answers.suggest(messages))
            messages.append(Message(id=number, role="user", content=given[-1]))
            messages.append(Message(id=number, role="agent", content="?", asked_topic=topic))
        assert sorted(given) == sorted([FIRST, STORY, TIME, REAL_TIME, NEED, GOALS])


def make_chat(questions: int) -> list[Message]:
    pair = [Message(id=1, role="agent", content="?"), Message(id=2, role="user", content="A")]
    return pair * (questions + 1)


async def test_the_demo_interview_ends_after_five_questions(openai):
    knowledge = Knowledge(
        topics=make_topics("partial"), contradictions=[Contradiction(id=1, **CLASH)]
    )
    finish = make_turn(next_move="finish", asked_topic=None)
    openai.results = [make_turn(), finish]
    turn = await agent_service.next_turn(openai, knowledge, make_chat(5), lambda _: None, True)
    assert turn.next_move == "finish"
    assert "no questions left" in openai.calls[1]["note"]
    openai.results = [finish, finish]
    with pytest.raises(OpenAIFailure):
        await agent_service.next_turn(openai, knowledge, make_chat(4), lambda _: None, True)


@pytest.mark.parametrize(("story", "hellos"), [(FIRST, 1), ("I want to build a game.", 0)])
async def test_a_sample_person_says_hello_only_to_maya(
    visitor,
    openai,
    people,  # noqa: F811
    monkeypatch,
    story,
    hellos,
):
    monkeypatch.setattr(get_settings(), "sample_people_answer", True)
    await start_demo(visitor)
    chat = (await visitor.post("/api/conversations")).json()["id"]
    openai.results = [make_turn(next_move="finish", updated_topics=make_topics())]
    monkeypatch.setattr(agent_service, "find_problem", lambda *_: None)
    await say(visitor, chat, story)
    assert (await visitor.post(f"/api/conversations/{chat}/profile/confirm")).status_code == 204
    openai.results = [make_matches(1, 2)]
    await visitor.post("/api/cofounders/search")
    await connect(visitor, people[0][0])
    url = f"/api/connections/{(await connections(visitor))[0]['id']}"
    openai.results = [WRITTEN]
    assert (await visitor.post(f"{url}/sample-answer")).status_code == 204
    assert (await connections(visitor))[0]["result"]["summary"].startswith("Maya works")
    assert (await visitor.post(f"{url}/confirm")).status_code == 204
    assert (await visitor.post(f"{url}/confirm")).status_code == 409
    messages = (await visitor.get(f"{url}/messages")).json()["messages"]
    assert [m["content"] for m in messages] == [demo_service.HELLO] * hellos
    assert not any(m["is_mine"] for m in messages)


@pytest.mark.parametrize(
    ("text", "is_amount"),
    [
        ("You need $700 a month.", True),
        ("You need 3,500 dollars.", True),
        ("You need 3.5k USD.", True),
        ("A salary of 3,500 is needed.", True),
        ("You have savings for 8 months.", True),
        ("You can give 20 hours a week, and 14 cafes tested it.", False),
        ("No salary is needed. You can give 20 hours.", False),
        ("The expectations about money fit.", False),
    ],
)
def test_amounts_of_money_are_found(text, is_amount):
    assert (wording.find_amount_problem(text) is not None) == is_amount
