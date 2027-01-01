import asyncio
import json
from uuid import UUID, uuid4

import pytest

from app.models import knowledge_model
from app.services import conversation_service, rate_limit_service
from tests.conftest import make_topics, make_turn


@pytest.fixture
async def url(client) -> str:
    response = await client.post("/api/conversations")
    assert response.status_code == 201
    return f"/api/conversations/{response.json()['id']}"


async def say(client, url, content="I run a bakery"):
    return await client.post(f"{url}/messages", json={"content": content})


def last_event(response) -> dict:
    return json.loads(response.text.splitlines()[-1])


def status_of(response) -> str:
    return last_event(response)["reply"]["status"]


async def test_conversation_is_restored_after_refresh(client, openai, url):
    openai.results = [make_turn(reply="Why a bakery?")]
    response = await say(client, url)
    assert last_event(response)["reply"]["message"]["content"] == "Why a bakery?"
    streamed = [json.loads(line) for line in response.text.splitlines()[:-1]]
    assert "".join(event["text"] for event in streamed) == "Why a bakery?"
    view = (await client.get(url)).json()
    assert [m["role"] for m in view["messages"]] == ["agent", "user", "agent"]
    assert view["status"] == "active"
    assert view["has_more"] is False


async def test_learning_is_saved_as_structured_data(client, openai, url, pool):
    conversation_id = UUID(url.split("/")[-1])
    new = [{"first_statement": "full-time", "second_statement": "5 hours a week"}]
    openai.results = [
        make_turn(
            updated_topics=make_topics("partial")[:2],
            new_contradictions=new,
            next_move="challenge",
        )
    ]
    await say(client, url)
    knowledge = await knowledge_model.get_knowledge(pool, conversation_id)
    assert len(knowledge.topics) == 9
    assert sum(t.understanding == "partial" for t in knowledge.topics) == 2
    contradiction = knowledge.contradictions[0]
    assert contradiction.resolution is None

    resolved = [{"id": contradiction.id, "resolution": "5 hours"}]
    openai.results = [make_turn(resolved_contradictions=resolved)]
    await say(client, url, "5 hours is right")
    knowledge = await knowledge_model.get_knowledge(pool, conversation_id)
    assert knowledge.contradictions[0].resolution == "5 hours"


async def test_questions_are_counted_per_topic(client, openai, url, pool):
    async def counts() -> dict[str, int]:
        knowledge = await knowledge_model.get_knowledge(pool, UUID(url.split("/")[-1]))
        return {t.topic.value: t.questions_asked for t in knowledge.topics if t.questions_asked}

    assert await counts() == {"project_and_stage": 1}
    new = [{"first_statement": "full-time", "second_statement": "5 hours a week"}]
    openai.results = [
        make_turn(asked_topic="story"),
        make_turn(new_contradictions=new, next_move="challenge", asked_topic="story"),
        make_turn(user_wants_to_stop=True, asked_topic="story"),
    ]
    for _ in range(3):
        await say(client, url)
    assert await counts() == {"project_and_stage": 1, "story": 1}


async def test_message_survives_an_openai_failure_and_can_be_retried(client, openai, url):
    assert last_event(await say(client, url)) == {
        "type": "error",
        "error": "Right.co AI could not answer just now. Your message is saved.",
    }
    assert (await client.get(url)).json()["messages"][-1]["content"] == "I run a bakery"
    assert (await say(client, url, "again")).status_code == 409
    openai.results = [make_turn()]
    assert (await client.post(f"{url}/reply")).status_code == 200
    assert (await client.post(f"{url}/reply")).status_code == 409


async def test_only_one_reply_is_generated_at_a_time(client, openai, url):
    await say(client, url)
    openai.results = [make_turn(), make_turn()]
    responses = await asyncio.gather(*[client.post(f"{url}/reply") for _ in range(4)])
    assert sorted(r.status_code for r in responses) == [200, 409, 409, 409]


async def test_stopped_conversation_can_continue(client, openai, url):
    assert (await client.post(f"{url}/stop")).status_code == 204
    assert (await client.get(url)).json()["status"] == "stopped"
    openai.results = [make_turn(), make_turn(user_wants_to_stop=True)]
    assert status_of(await say(client, url)) == "active"
    assert status_of(await say(client, url, "let's stop here")) == "stopped"


async def test_a_finished_conversation_can_go_on(client, openai, url):
    openai.results = [
        make_turn(next_move="finish", updated_topics=make_topics()),
        make_turn(),
        make_turn(user_wants_to_stop=True),
    ]
    for _ in range(3):
        assert status_of(await say(client, url)) == "completed"


async def test_older_messages_are_paginated(client, openai, url, monkeypatch):
    monkeypatch.setattr(conversation_service, "PAGE_SIZE", 2)
    openai.results = [make_turn()]
    await say(client, url)
    page = (await client.get(url)).json()
    assert page["has_more"] is True
    older = (await client.get(url, params={"before": page["messages"][0]["id"]})).json()
    assert [m["role"] for m in older["messages"]] == ["agent"]
    assert older["has_more"] is False


@pytest.mark.parametrize("content", ["", "   ", "x" * 4001, "a\x00b"])
async def test_invalid_messages_are_rejected(client, url, content):
    response = await say(client, url, content)
    assert response.status_code == 422
    assert response.json() == {"error": "That request is not valid."}


async def test_unknown_conversation(client):
    assert (await client.get(f"/api/conversations/{uuid4()}")).status_code == 404
    assert (await say(client, f"/api/conversations/{uuid4()}")).status_code == 404


async def test_sql_in_a_message_is_only_text(client, openai, url):
    openai.results = [make_turn()]
    attack = "'); drop table messages; --"
    await say(client, url, attack)
    assert (await client.get(url)).json()["messages"][1]["content"] == attack


async def test_rate_limit_applies_and_resets(client, openai, url, pool, monkeypatch):
    monkeypatch.setitem(rate_limit_service.LIMITS, "messages-user", {60: 2})
    openai.results = [make_turn(), make_turn()]
    assert (await say(client, url)).status_code == 200
    assert (await say(client, url)).status_code == 429
    await pool.execute("update rate_limits set started_at = now() - interval '2 minutes'")
    assert (await say(client, url)).status_code == 200


async def test_every_table_has_row_level_security_without_policies(pool):
    tables = await pool.fetch(
        """
        select relname, relrowsecurity from pg_class
        where relnamespace = 'rightco_test'::regnamespace and relkind = 'r'
        """
    )
    assert len(tables) == 17
    assert all(table["relrowsecurity"] for table in tables)
    policies = "select count(*) from pg_policies where schemaname = 'rightco_test'"
    assert await pool.fetchval(policies) == 0


async def test_retry_after_a_failure_does_not_save_the_message_twice(client, openai, url):
    await say(client, url)
    openai.results = [make_turn()]
    await client.post(f"{url}/reply")
    view = (await client.get(url)).json()
    assert [m["role"] for m in view["messages"]] == ["agent", "user", "agent"]
    assert "I run a bakery" in openai.calls[-1]["data"]


async def test_simultaneous_messages_are_saved_once(client, openai, url):
    openai.results = [make_turn(), make_turn()]
    openai.during_call = lambda: asyncio.sleep(0.2)
    responses = await asyncio.gather(*[say(client, url) for _ in range(3)])
    assert sorted(r.status_code for r in responses) == [200, 409, 409]
    assert len((await client.get(url)).json()["messages"]) == 3


async def test_no_connection_is_held_while_openai_answers(client, openai, url, pool):
    in_use = []

    async def record_connections():
        in_use.append(pool.get_size() - pool.get_idle_size())

    openai.results = [make_turn()]
    openai.during_call = record_connections
    await say(client, url)
    assert in_use == [0]


async def test_stop_while_the_agent_is_thinking_still_counts(client, openai, url):
    openai.results = [make_turn()]
    openai.during_call = lambda: client.post(f"{url}/stop")
    assert status_of(await say(client, url)) == "stopped"
    assert (await client.get(url)).json()["status"] == "stopped"


async def test_reply_is_saved_even_if_the_user_leaves(client, openai, url, pool):
    user_id = await pool.fetchval("select id from users")
    openai.results = [make_turn(reply="Why a bakery?")]
    conversation_id = UUID(url.split("/")[-1])
    events = await conversation_service.send_message(pool, openai, conversation_id, user_id, "Hi")
    await anext(events)
    await events.aclose()
    for _ in range(50):
        messages = (await client.get(url)).json()["messages"]
        if len(messages) == 3:
            break
        await asyncio.sleep(0.05)
    assert messages[-1]["content"] == "Why a bakery?"
