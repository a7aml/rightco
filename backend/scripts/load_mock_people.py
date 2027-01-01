"""Add 200 mock people with finished profiles, and write their logins to table.txt.

python -m scripts.load_mock_people
"""

import asyncio
import csv
import secrets
from pathlib import Path

import asyncpg

from app.config import get_settings
from app.database import create_pool
from app.models import shared_profile_model
from app.schemas.knowledge import Topic
from app.schemas.shared_profile import SharedProfile
from app.services.password_service import hash_password
from app.services.search_service import hide_private
from scripts.load_mock_connections import describe_tasks

PEOPLE_FILE = Path(__file__).parent / "mock_people.csv"
# The same people in the same order, written for other readers.
SHARED_FILE = Path(__file__).parent / "mock_people_shared.csv"
LOGINS_FILE = Path(__file__).parents[2] / "table.txt"
FIRST_MESSAGE = "Hi, I'm Right.co. This is a Sample conversation, made for testing."
NO_TASK = "Search for a co-founder"
LAST_MESSAGE = "I have what I need. Your profile is ready."


async def load(pool: asyncpg.Pool, logins_file: Path) -> int:
    if await pool.fetchval("select exists (select 1 from users where is_mock)"):
        raise SystemExit("The mock people are already in the database.")
    people = _read(PEOPLE_FILE)
    logins = [(p["name"], email_of(p["name"]), secrets.token_urlsafe(12)) for p in people]
    hashes = await asyncio.gather(*[hash_password(password) for _, _, password in logins])
    async with pool.acquire() as conn, conn.transaction():
        ids = await _add_users(conn, logins, hashes)
        await _add_topics(conn, ids, people)
        await add_shared_profiles(conn)
        # Written before the commit, so the accounts never exist without their passwords.
        await asyncio.to_thread(logins_file.write_text, format_table(logins), "utf-8")
    return len(people)


def _read(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8", newline="") as file:
        return list(csv.DictReader(file, delimiter="|"))


async def add_shared_profiles(conn: asyncpg.Connection) -> int:
    """Return how many mock people now have the text that others read."""
    ids = dict(await conn.fetch("select email, id from users where is_mock"))
    people = [p for p in _read(SHARED_FILE) if email_of(p["name"]) in ids]
    for person in people:
        shared = SharedProfile(summaries=hide_private({topic: person[topic] for topic in Topic}))
        await shared_profile_model.save(conn, ids[email_of(person["name"])], shared)
    return len(people)


def email_of(name: str) -> str:
    return f"mock.{name.lower().replace(' ', '.')}@example.com"


def format_table(logins: list[tuple[str, str, str]]) -> str:
    tasks = describe_tasks()
    rows = [("Name", "Email", "Password", "What to try")]
    rows += [(*login, tasks.get(login[0], NO_TASK)) for login in logins]
    lines = [f"{name:<24}{email:<46}{password:<20}{task}" for name, email, password, task in rows]
    return "Mock people only. Do not share or commit this file.\n\n" + "\n".join(lines) + "\n"


async def _add_users(
    conn: asyncpg.Connection, logins: list[tuple[str, str, str]], hashes: list[str]
) -> list[str]:
    """Return the ids of their finished conversations, in the same order."""
    rows = await conn.fetch(
        """
        with people as (
            select * from unnest($1::text[], $2::text[], $3::text[]) as p (name, email, hash)
        ), added as (
            insert into users (name, email, password_hash, is_mock)
            select name, email, hash, true from people returning id, email
        ), started as (
            insert into conversations (user_id, status, profile_confirmed_at)
            select id, 'completed', now() from added returning id, user_id
        )
        select added.email, started.id from started join added on added.id = started.user_id
        """,
        [name for name, _, _ in logins],
        [email for _, email, _ in logins],
        hashes,
    )
    ids = {row["email"]: row["id"] for row in rows}
    return [ids[email] for _, email, _ in logins]


async def _add_topics(
    conn: asyncpg.Connection, conversation_ids: list[str], people: list[dict[str, str]]
) -> None:
    topics = [
        (conversation_id, topic.value, person[topic])
        for conversation_id, person in zip(conversation_ids, people, strict=True)
        for topic in Topic
    ]
    await conn.execute(
        """
        insert into topics (conversation_id, topic, understanding, summary, facts, missing)
        select id, topic, 'enough', summary, '{}', '{}'
        from unnest($1::uuid[], $2::text[], $3::text[]) as t (id, topic, summary)
        """,
        *map(list, zip(*topics, strict=True)),
    )
    await conn.execute(
        """
        insert into messages (conversation_id, role, content)
        select id, 'agent', content from unnest($1::uuid[]) as c (id)
        cross join unnest($2::text[]) as m (content)
        """,
        conversation_ids,
        [FIRST_MESSAGE, LAST_MESSAGE],
    )


async def main() -> None:
    async with await create_pool(get_settings().database_url.get_secret_value()) as pool:
        count = await load(pool, LOGINS_FILE)
    print(f"Added {count} mock people. Their logins are in {LOGINS_FILE}")


if __name__ == "__main__":
    asyncio.run(main())
