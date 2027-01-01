"""Give some mock people an open chat with messages. Needs load_mock_people first.

python -m scripts.load_mock_connections
"""

import asyncio
import json
from pathlib import Path
from uuid import UUID

import asyncpg

from app.config import get_settings
from app.database import create_pool
from app.models import label_model
from app.services.wording import ANY_FOUNDER, fill_name, hide_identity

COUPLES_FILE = Path(__file__).parent / "mock_connections.json"


async def load(pool: asyncpg.Pool) -> int:
    """Return how many messages were added. Nothing is saved when anything fails."""
    couples = json.loads(COUPLES_FILE.read_text(encoding="utf-8"))
    async with pool.acquire() as conn, conn.transaction():
        ids = dict(await conn.fetch("select name, id from users where is_mock"))
        if any(couple[side] not in ids for couple in couples for side in ("sender", "receiver")):
            raise SystemExit("Load the mock people first.")
        connection_ids = [await _find_connection(conn, couple, ids) for couple in couples]
        if all(connection_ids):
            raise SystemExit("The mock co-founders are already in the database.")
        for place, couple in enumerate(couples):
            connection_ids[place] = connection_ids[place] or await _connect(conn, couple, ids)
        await _add_messages(conn, couples, connection_ids, ids)
        for couple, connection_id in zip(couples, connection_ids, strict=True):
            await _mark_read(conn, connection_id, couple["unread"])
    return sum(len(couple["messages"]) for couple in couples)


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
    sender_id, receiver_id = ids[couple["sender"]], ids[couple["receiver"]]
    await label_model.assign(conn, sender_id, [receiver_id])
    await label_model.assign(conn, receiver_id, [sender_id])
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
