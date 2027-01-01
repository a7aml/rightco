"""Give some mock people an open chat or an open request. Needs load_mock_people first.

python -m scripts.load_mock_connections
"""

import asyncio
import csv
import json
from pathlib import Path
from uuid import UUID

import asyncpg

from app.config import get_settings
from app.database import create_pool
from app.models import connection_model, label_model
from app.services.wording import ANY_FOUNDER, fill_name, hide_identity

COUPLES_FILE = Path(__file__).parent / "mock_connections.json"
REQUESTS_FILE = Path(__file__).parent / "mock_requests.csv"
SIDES = ("sender", "receiver")


async def load(pool: asyncpg.Pool) -> int:
    """Return how many messages were added. Nothing is saved when anything fails."""
    couples, requests = read_couples(), read_requests()
    async with pool.acquire() as conn, conn.transaction():
        ids = dict(await conn.fetch("select name, id from users where is_mock"))
        if any(couple[side] not in ids for couple in couples + requests for side in SIDES):
            raise SystemExit("Load the mock people first.")
        connection_ids = [await _find_connection(conn, couple, ids) for couple in couples]
        if all(connection_ids):
            raise SystemExit("The mock co-founders are already in the database.")
        for place, couple in enumerate(couples):
            connection_ids[place] = connection_ids[place] or await _connect(conn, couple, ids)
        await _add_messages(conn, couples, connection_ids, ids)
        for request in requests:
            await _add_request(conn, request, ids)
        for couple, connection_id in zip(couples, connection_ids, strict=True):
            await _mark_read(conn, connection_id, couple["unread"])
    return sum(len(couple["messages"]) for couple in couples)


def read_couples() -> list[dict]:
    return json.loads(COUPLES_FILE.read_text(encoding="utf-8"))


def read_requests() -> list[dict[str, str]]:
    with REQUESTS_FILE.open(encoding="utf-8", newline="") as file:
        return list(csv.DictReader(file, delimiter="|"))


def describe_tasks() -> dict[str, str]:
    """What a tester can try with each person who already has a chat or a request."""
    tasks = {}
    for couple in read_couples():
        sender, receiver = couple["sender"], couple["receiver"]
        tasks |= {sender: f"Open chat with {receiver}", receiver: f"Open chat with {sender}"}
    for request in read_requests():
        sender, receiver = request["sender"], request["receiver"]
        tasks[sender] = f"Sent a request to {receiver}"
        tasks[receiver] = f"Accept the request from {sender} and do the interview"
    return tasks


async def _find_connection(
    conn: asyncpg.Connection, couple: dict, ids: dict[str, UUID]
) -> UUID | None:
    return await conn.fetchval(
        """
        select id from connections
        where sender_id = $1 and receiver_id = $2 and status = 'accepted'
        """,
        ids[couple["sender"]],
        ids[couple["receiver"]],
    )


async def _connect(conn: asyncpg.Connection, couple: dict, ids: dict[str, UUID]) -> UUID:
    sender_id, receiver_id = await _introduce(conn, couple, ids)
    return await conn.fetchval(
        """
        insert into connections (
            sender_id, receiver_id, status, introduction, sender_brings, receiver_brings,
            alignment, interview_summary, receiver_interview_summary, sender_yes, receiver_yes,
            created_at
        )
        values ($1, $2, 'accepted', $3, $4, $5, $6, $7, $8, true, true,
            now() - make_interval(hours => $9))
        returning id
        """,
        sender_id,
        receiver_id,
        fill_name(hide_identity(couple["introduction"], couple["sender"]), ANY_FOUNDER),
        couple["sender_brings"],
        couple["receiver_brings"],
        couple["alignment"],
        hide_identity(couple["sender_summary"], couple["receiver"]),
        hide_identity(couple["receiver_summary"], couple["sender"]),
        # A day before the first message.
        couple["messages"][0][1] + 24,
    )


async def _add_request(conn: asyncpg.Connection, request: dict, ids: dict[str, UUID]) -> None:
    """Nobody has said yes here, so both people have to log in and decide."""
    sender_id, receiver_id = await _introduce(conn, request, ids)
    suggestion = {
        "user_brings": request["sender_brings"],
        "person_brings": request["receiver_brings"],
        **{key: request[key] for key in ("concern", "question", "introduction")},
    }
    await connection_model.create(conn, sender_id, receiver_id, suggestion)


async def _introduce(
    conn: asyncpg.Connection, pair: dict, ids: dict[str, UUID]
) -> tuple[UUID, UUID]:
    """Give both people a letter for each other."""
    sender_id, receiver_id = ids[pair["sender"]], ids[pair["receiver"]]
    await label_model.assign(conn, sender_id, [receiver_id])
    await label_model.assign(conn, receiver_id, [sender_id])
    return sender_id, receiver_id


async def _add_messages(
    conn: asyncpg.Connection,
    couples: list[dict],
    connection_ids: list[UUID],
    ids: dict[str, UUID],
) -> None:
    messages = [
        (connection_id, ids[couple[side]], text, hours_ago)
        for couple, connection_id in zip(couples, connection_ids, strict=True)
        for side, hours_ago, text in couple["messages"]
    ]
    # The app sorts by id, so the oldest message of all chats goes in first.
    messages.sort(key=lambda message: -message[3])
    await conn.executemany(
        """
        insert into direct_messages (connection_id, sender_id, content, created_at)
        values ($1, $2, $3, now() - make_interval(hours => $4))
        """,
        messages,
    )


async def _mark_read(conn: asyncpg.Connection, connection_id: UUID, unread: int) -> None:
    """Everything is read, except the last messages for the person who did not write them."""
    await conn.execute(
        """
        with latest as (
            select id, sender_id from direct_messages
            where connection_id = $1 order by id desc limit $2 + 1
        ), marks as (
            select max(id) as last_id, min(id) as read_id,
                (select sender_id from latest order by id desc limit 1) as writer_id
            from latest
        )
        update connections set
            sender_read_id = case when sender_id = writer_id then last_id else read_id end,
            receiver_read_id = case when receiver_id = writer_id then last_id else read_id end
        from marks where connections.id = $1
        """,
        connection_id,
        unread,
    )


async def main() -> None:
    async with await create_pool(get_settings().database_url.get_secret_value()) as pool:
        count = await load(pool)
    print(f"The mock co-founders are connected, with {count} new messages.")


if __name__ == "__main__":
    asyncio.run(main())
