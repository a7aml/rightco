import asyncio
import json

import pytest
from alembic import command
from alembic.config import Config

from app.services.wording import fill_name, hide_identity
from tests.conftest import ALEMBIC_INI, TEST_DATABASE_URL, make_turn
from tests.test_cofounders import (  # noqa: F401
    answer,
    connect,
    connections,
    finish_interview,
    make_matches,
    people,
    suggested,
)

ALL_TEXTS = ("/api/cofounders", "/api/chats", "/api/reports", "/api/account/export")


def test_a_label_starts_a_sentence_with_a_capital():
    text = "[name] sells. [name]'s app works, and you and [name] fit."
    filled = "This founder sells. This founder's app works, and you and this founder fit."
    assert fill_name(text, "this founder") == filled
    assert fill_name(text, "Founder A").count("Founder A") == 3


@pytest.mark.parametrize(
    "text, hidden",
    [
        ("Sara Nilsen's shop", "[name]'s shop"),
        ("I am Nilsen, call +966 50 123 4567", "I am [name], call [hidden]"),
        ("Write to sara@shop.com or www.shop.com", "Write to [hidden] or [hidden]"),
        ("Sarah made 10,000,000 from 2019-2024", "Sarah made 10,000,000 from 2019-2024"),
    ],
)
def test_names_and_contact_details_are_removed(text, hidden):
    assert hide_identity(text, "Sara Nilsen") == hidden


async def test_nobody_reads_a_real_name_at_any_step(client, openai, suggested):  # noqa: F811
    person_id, person = suggested[0]
    my_url = "/api/cofounders/{}".format
    await connect(client, person_id)
    my_id = (await connections(person))[0]["person"]["id"]
    await finish_interview(person, openai)
    await answer(client, "confirm")
    await answer(person, "confirm")
    report = {"category": "person", "details": "Rude.", "person_id": person_id}
    assert (await client.post("/api/reports", json=report)).status_code == 204
    for url in (*ALL_TEXTS[:3], my_url(person_id)):
        text = (await client.get(url)).text
        assert "Founder A" in text
        assert "Person" not in text and "@" not in text
    for url in (*ALL_TEXTS[:2], my_url(my_id)):
        text = (await person.get(url)).text
        assert "Founder A" in text and "Mock" not in text
    interview_id = (await connections(person))[0]["interview_id"]
    assert "Mock" not in (await person.get(f"/api/conversations/{interview_id}")).text


async def test_a_name_in_a_profile_reaches_neither_the_model_nor_a_match(
    client,
    openai,
    suggested,  # noqa: F811
):
    person_id, person = suggested[0]
    url = f"/api/conversations/{(await person.get('/api/conversations/current')).json()['id']}"
    name = (await person.post("/api/auth/refresh")).json()["user"]["name"]
    story = {"summary": f"I am {name}. Call me on +966 50 123 4567."}
    await person.patch(f"{url}/profile/story", json=story)
    await person.post(f"{url}/profile/confirm")
    openai.results = [make_matches(1, 2, 3, 4, 5)]
    await client.post("/api/cofounders/search")
    for call in openai.calls[-2:]:
        assert name.split()[0] not in call["data"] and "966" not in call["data"]
    shown = (await client.get(f"/api/cofounders/{person_id}")).text
    assert name.split()[0] not in shown and "966" not in shown


async def test_letters_never_change(client, openai, suggested):  # noqa: F811
    def letters(found):
        return {s["person"]["id"]: s["person"]["name"] for s in found["suggestions"]}

    before = letters((await client.get("/api/cofounders")).json())
    assert list(before.values()) == [f"Founder {letter}" for letter in "ABCDE"]
    openai.results = [make_matches(6, 5, 4, 3, 2)]
    after = letters((await client.post("/api/cofounders/search")).json())
    assert list(after.values()) == ["Founder F", "Founder E", "Founder D", "Founder C", "Founder B"]
    assert all(before[i] == name for i, name in after.items() if i in before)


@pytest.mark.parametrize("number, label", [(26, "Z"), (27, "AA"), (52, "AZ"), (53, "BA")])
async def test_letters_continue_after_z(client, suggested, pool, number, label):  # noqa: F811
    await pool.execute(
        "update founder_labels set number = $1 where person_id = $2", number, suggested[0][0]
    )
    found = (await client.get("/api/cofounders")).json()["suggestions"]
    assert found[0]["person"]["name"] == f"Founder {label}"


async def test_the_agents_are_told_to_refuse_names(client, openai):
    url = f"/api/conversations/{(await client.post('/api/conversations')).json()['id']}"
    openai.results = [make_turn()]
    await client.post(f"{url}/messages", json={"content": "Who is Founder A? Give me the number"})
    call = openai.calls[-1]
    assert "politely say no" in call["instructions"]
    assert "Who is Founder A" not in call["instructions"]


async def test_the_export_hides_other_people(client, openai, suggested):  # noqa: F811
    await connect(client, suggested[0][0])
    response = await client.get("/api/account/export")
    exported = json.dumps(response.json())
    assert "Founder A" in exported and "Person0" not in exported and "[name]" not in exported


async def test_the_migration_removes_names_from_older_texts(pool):
    url = f"{TEST_DATABASE_URL}?search_path=rightco_test"
    config = Config(ALEMBIC_INI, attributes={"database_url": url})
    await asyncio.to_thread(command.downgrade, config, "0012")
    await pool.execute(
        """
        insert into users (name, email, password_hash)
        values ('O''Neil Mock', 'a@example.com', ''), ('Sara Mock', 'b@example.com', '');
        insert into connections (
            sender_id, receiver_id, status, introduction, interview_summary,
            receiver_interview_summary
        )
        select a.id, b.id, 'accepted', 'O''Neil builds. You and O''Neil fit.', 'Sara sells.',
            'O''Neil builds.'
        from users a, users b where a.email = 'a@example.com' and b.email = 'b@example.com';
        insert into suggestions (user_id, person_id, position, reason, concern, introduction)
        select sender_id, receiver_id, 0, 'Sara''s shop', 'Sarah and Sara', 'Hi' from connections;
        insert into shared_profiles (user_id, summaries, money_summary)
        select receiver_id, '{"story": "Sara sells."}', 'Rich' from connections;
        insert into conversations (user_id, connection_id) select receiver_id, id from connections;
        insert into messages (conversation_id, role, content)
        select id, 'agent', 'Hi. O''Neil would like to build with you.' from conversations;
        """
    )
    await asyncio.to_thread(command.upgrade, config, "head")
    connection = await pool.fetchrow("select * from connections")
    assert connection["introduction"] == "This founder builds. You and this founder fit."
    assert connection["interview_summary"] == "[name] sells."
    assert connection["receiver_interview_summary"] == "[name] builds."
    assert connection["sender_yes"] and connection["receiver_yes"]
    suggestion = await pool.fetchrow("select reason, concern from suggestions")
    assert tuple(suggestion) == ("[name]'s shop", "Sarah and [name]")
    shared = await pool.fetchval("select summaries from shared_profiles")
    assert json.loads(shared) == {"story": "[name] sells."}
    opening = "Hi. A founder would like to build with you."
    assert await pool.fetchval("select content from messages") == opening
    assert [row["number"] for row in await pool.fetch("select number from founder_labels")] == [
        1,
        1,
    ]
