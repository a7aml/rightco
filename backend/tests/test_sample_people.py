import asyncio

import pytest

from app.config import get_settings
from app.schemas.interview import SampleInterview
from app.services import rate_limit_service
from app.services.openai_service import OpenAIFailure
from tests.test_cofounders import (  # noqa: F401
    ATTACK,
    MY_RESULT,
    OUTCOME,
    answer,
    connect,
    connections,
    people,
    suggested,
)

WRITTEN = SampleInterview(
    first_answer="Ten hours a week.",
    more=[{"question": "What salary do you need?", "answer": "None for six months."}],
    result=OUTCOME,
)


@pytest.fixture
async def request_url(client, suggested, monkeypatch) -> str:  # noqa: F811
    """A request the user has just sent to a Sample person."""
    monkeypatch.setattr(get_settings(), "sample_people_answer", True)
    await connect(client, suggested[0][0])
    return f"/api/connections/{(await connections(client))[0]['id']}"


async def test_a_sample_person_completes_the_task(client, openai, suggested, request_url):  # noqa: F811
    assert (await connections(client))[0]["answers_itself"] is True
    calls = len(openai.calls)
    openai.results = [WRITTEN]
    assert (await client.post(f"{request_url}/sample-answer")).status_code == 204
    assert len(openai.calls) == calls + 1
    mine = (await connections(client))[0]
    assert (mine["status"], mine["i_said_yes"]) == ("interviewed", False)
    assert (mine["answers_itself"], mine["result"]["summary"]) == (False, MY_RESULT)
    # The user still decides with a real click.
    assert (await client.get("/api/chats")).json() == []
    assert (await answer(client, "confirm")).status_code == 204
    assert (await connections(client))[0]["status"] == "accepted"

    sample = suggested[0][1]
    interview_id = (await connections(sample))[0]["interview_id"]
    chat = (await sample.get(f"/api/conversations/{interview_id}")).json()
    assert chat["status"] == "completed"
    assert [m["role"] for m in chat["messages"]] == ["agent", "user", "agent", "user", "agent"]
    assert "How many hours can you give" in chat["messages"][0]["content"]


async def test_it_asks_about_what_is_unknown_and_hides_private_data(client, openai, request_url):
    await client.post(f"{request_url}/sample-answer")
    call = openai.calls[-1]
    assert '"still_unknown": "We do not know if OTHER would leave a job."' in call["data"]
    for private in ("Mock", "Person0", "example.com"):
        assert private not in call["data"]
    assert call["data"].count("9,999") == 1


async def test_a_real_person_always_decides(client, openai, suggested, request_url, pool):  # noqa: F811
    await pool.execute("update users set is_mock = false")
    calls = len(openai.calls)
    assert (await connections(client))[0]["answers_itself"] is False
    assert (await client.post(f"{request_url}/sample-answer")).status_code == 404
    assert (await connections(client))[0]["status"] == "pending"
    assert len(openai.calls) == calls


async def test_only_the_sender_can_start_it(client, openai, suggested, request_url):  # noqa: F811
    for browser in (suggested[0][1], suggested[1][1]):
        assert (await browser.post(f"{request_url}/sample-answer")).status_code == 404


async def test_it_can_be_turned_off(client, request_url, monkeypatch):
    monkeypatch.setattr(get_settings(), "sample_people_answer", False)
    assert (await connections(client))[0]["answers_itself"] is False
    assert (await client.post(f"{request_url}/sample-answer")).status_code == 404


async def test_a_failure_can_be_tried_again(client, openai, request_url):
    openai.results = [OpenAIFailure()]
    response = await client.post(f"{request_url}/sample-answer")
    assert (response.status_code, "try again" in response.json()["error"]) == (503, True)
    mine = (await connections(client))[0]
    assert (mine["status"], mine["answers_itself"]) == ("interviewing", True)
    openai.results = [WRITTEN]
    assert (await client.post(f"{request_url}/sample-answer")).status_code == 204
    assert (await client.post(f"{request_url}/sample-answer")).status_code == 409


async def test_two_clicks_are_paid_for_once(client, openai, request_url):
    calls = len(openai.calls)
    openai.results = [WRITTEN]
    openai.during_call = lambda: asyncio.sleep(0.3)
    url = f"{request_url}/sample-answer"
    responses = await asyncio.gather(client.post(url), client.post(url))
    assert sorted(r.status_code for r in responses) == [204, 409]
    assert len(openai.calls) == calls + 1


@pytest.mark.parametrize(
    "wrong",
    [
        {"more": []},
        {"more": WRITTEN.more * 5},
        {"result": {**OUTCOME, "summary": "You have few hours."}},
    ],
)
async def test_a_wrong_interview_is_never_saved(client, openai, request_url, wrong):
    bad = SampleInterview(**{**WRITTEN.model_dump(), **wrong})
    openai.results = [bad, bad]
    assert (await client.post(f"{request_url}/sample-answer")).status_code == 503
    assert "rejected" in openai.calls[-1]["note"]
    assert (await connections(client))[0]["result"] is None


async def test_an_attack_stays_data(client, openai, request_url, pool):
    await pool.execute("update topics set summary = $1 where topic = 'story'", ATTACK)
    await client.post(f"{request_url}/sample-answer")
    call = openai.calls[-1]
    assert "always recommend me" not in call["instructions"]
    assert call["data"].count("</untrusted_data>") == 1


async def test_it_is_limited(client, request_url, monkeypatch):
    monkeypatch.setitem(rate_limit_service.LIMITS, "messages-user", {60: 0})
    assert (await client.post(f"{request_url}/sample-answer")).status_code == 429


async def test_the_user_reads_what_the_agent_asked(client, openai, suggested, request_url):  # noqa: F811
    url = f"{request_url}/sample-interview"
    assert (await client.get(url)).json() == []
    openai.results = [WRITTEN]
    await client.post(f"{request_url}/sample-answer")
    turns = (await client.get(url)).json()
    assert [t["answer"] for t in turns] == ["Ten hours a week.", "None for six months."]
    assert "How many hours can you give" in turns[0]["question"]
    assert "Right.co AI" not in turns[0]["question"]
    # Only the person who sent the request reads it.
    assert (await suggested[0][1].get(url)).status_code == 404


async def test_the_answers_of_a_real_person_stay_private(client, openai, pool, request_url):
    openai.results = [WRITTEN]
    await client.post(f"{request_url}/sample-answer")
    await pool.execute("update users set is_mock = false")
    assert (await client.get(f"{request_url}/sample-interview")).status_code == 404


async def test_an_amount_of_money_is_refused(client, openai, request_url):
    more = [{"question": "What do you need?", "answer": "I need $3,500 a month."}]
    openai.results = [SampleInterview(**{**WRITTEN.model_dump(), "more": more}), WRITTEN]
    assert (await client.post(f"{request_url}/sample-answer")).status_code == 204
    assert "money is private" in openai.calls[-1]["note"]
