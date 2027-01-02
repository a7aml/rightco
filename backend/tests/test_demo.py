from decimal import Decimal

import pytest

from app.config import Settings, get_settings
from app.schemas.conversation import Message
from app.schemas.interview import InterviewTurn
from app.schemas.knowledge import Contradiction, Knowledge
from app.services import agent_service, demo_answers, rate_limit_service, wording
from app.services.demo_answers import FIRST, GOALS, NEED, REAL_TIME, STORY, TIME
from app.services.openai_service import OpenAIFailure
from app.services.prompt import DEMO_INSTRUCTIONS, INSTRUCTIONS
from tests.conftest import make_topics, make_turn, new_browser
from tests.test_cofounders import OUTCOME

START = demo_answers.read_start()
SENDERS = [START.chat.sender, *[request.sender for request in START.requests]]
CLASH = {"first_statement": "Full-time.", "second_statement": "A 40-hour job."}


@pytest.fixture
async def samples(pool, monkeypatch) -> None:
    monkeypatch.setattr(get_settings(), "sample_people_answer", True)
    await pool.executemany(
        """
        insert into users (name, email, password_hash, is_mock) values ('Sample', $1, 'x', true)
        """,
        [(email,) for email in SENDERS],
    )


async def start_demo(browser) -> dict:
    response = await browser.post("/api/auth/demo")
    assert response.status_code == 201
    browser.headers["Authorization"] = f"Bearer {response.json()['access_token']}"
    return response.json()


async def say(browser, chat: str, text: str) -> str:
    response = await browser.post(f"/api/conversations/{chat}/messages", json={"content": text})
    assert response.status_code == 200, response.text
    return response.text


async def waiting(browser) -> list[dict]:
    return (await browser.get("/api/cofounders")).json()["connections"]


async def test_every_demo_starts_the_same_and_apart(visitor, samples):
    first = await start_demo(visitor)
    assert (first["user"]["name"], first["user"]["is_demo"]) == ("Maya", True)
    async with new_browser() as other:
        second = await start_demo(other)
        assert second["user"]["id"] != first["user"]["id"]
        chat = (await visitor.get("/api/chats")).json()[0]
        # What one visitor changes never reaches the next one.
        url = f"/api/connections/{chat['connection_id']}/messages"
        assert (await visitor.post(url, json={"content": "Only mine"})).status_code == 201
        assert (await other.get(url)).status_code == 404
        theirs = (await other.get("/api/chats")).json()
        assert len(theirs) == 1 and theirs[0]["unread"] == 2
        assert theirs[0]["last_message"]["content"] == START.chat.messages[-1][2]
        for browser in (visitor, other):
            found = await waiting(browser)
            assert [c["status"] for c in found] == ["accepted"] + ["pending"] * 3
            assert {c["person"]["name"] for c in found} == {f"Founder {x}" for x in "ABCD"}
            assert not any(c["sent_by_me"] for c in found)


async def test_a_demo_needs_our_frontend_and_has_a_limit(visitor, samples, monkeypatch):
    response = await visitor.post("/api/auth/demo", headers={"Origin": "https://evil.example"})
    assert response.status_code == 403
    monkeypatch.setitem(rate_limit_service.LIMITS, "demo-ip", {60: 1})
    await start_demo(visitor)
    assert (await visitor.post("/api/auth/demo")).status_code == 429


async def test_a_refresh_continues_the_same_demo(visitor, samples):
    started = await start_demo(visitor)
    again = (await visitor.post("/api/auth/refresh")).json()
    assert again["user"] == started["user"]


async def test_old_demos_are_deleted_and_real_accounts_stay(client, pool, samples):
    async with new_browser() as browser:
        old = (await start_demo(browser))["user"]["id"]
    await pool.execute("update users set created_at = now() - interval '8 days'")
    await start_demo(client)
    assert not await pool.fetchval("select exists (select 1 from users where id = $1)", old)
    assert await pool.fetchval("select count(*) from users where not is_demo and not is_mock") == 1
    assert await pool.fetchval("select count(*) from users where is_mock") == 4


async def test_the_budget_of_one_demo_covers_every_openai_call(
    visitor, openai, samples, monkeypatch
):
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


async def test_maya_has_an_answer_for_every_question(visitor, openai, samples):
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
            given.append(demo_answers.suggest(messages, is_interview=False))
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


async def test_a_waiting_request_becomes_an_interview_and_then_a_chat(visitor, openai, samples):
    await start_demo(visitor)
    request = next(c for c in await waiting(visitor) if c["status"] == "pending")
    url = f"/api/connections/{request['id']}"
    assert (await visitor.post(f"{url}/accept")).status_code == 204
    interview = next(c for c in await waiting(visitor) if c["id"] == request["id"])["interview_id"]
    opening = (await visitor.get(f"/api/conversations/{interview}")).json()["messages"][-1]
    answers = {r.question: r.answer for r in START.requests}
    assert opening["suggested_answer"] == answers[opening["content"].split("\n\n")[-1]]
    asks = {"handover": "none", "next_move": "ask", "result": None, "reply": "How do you decide?"}
    openai.results = [
        InterviewTurn(asked_topic="working_style", **asks),
        InterviewTurn(
            handover="none", next_move="finish", asked_topic=None, reply="Thanks.", result=OUTCOME
        ),
    ]
    assert "direct feedback and short written notes" in await say(visitor, interview, "Hi")
    assert '"suggested_answer":null' in await say(visitor, interview, "Hi again")
    assert (await visitor.post(f"{url}/confirm")).status_code == 204
    # The Sample person says yes alone, so the chat opens at once.
    assert request["id"] in [c["connection_id"] for c in (await visitor.get("/api/chats")).json()]


async def test_a_real_sender_still_has_to_click(client, pool, samples):
    await pool.execute("update users set is_mock = false")
    await start_demo(client)
    await pool.execute("update users set is_mock = false")
    user = await pool.fetchval("select id from users where is_demo")
    sender = await pool.fetchval("select id from users where email = $1", SENDERS[1])
    connection = await pool.fetchval(
        """
        insert into connections (sender_id, receiver_id, introduction, status)
        values ($1, $2, 'Hi', 'interviewed') returning id
        """,
        sender,
        user,
    )
    assert (await client.post(f"/api/connections/{connection}/confirm")).status_code == 204
    status = await pool.fetchval("select status from connections where id = $1", connection)
    assert status == "interviewed"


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


def test_the_ready_texts_keep_our_own_rules():
    summaries = (START.chat.sender_summary, START.chat.receiver_summary)
    assert wording.find_wording_problem(*summaries) is None
    texts = [r.answer for r in START.requests] + demo_answers.INTERVIEW_ORDER
    assert wording.find_amount_problem(*summaries, *texts) is None
