from uuid import UUID

import asyncpg

from app.models import shared_profile_model
from app.models.cofounder_model import get_confirmed_summaries
from app.models.label_model import label_of
from app.schemas.interview import Alignment, Interview
from app.schemas.knowledge import Topic


async def get_interview(conn: asyncpg.Connection, conversation_id: UUID) -> Interview | None:
    """Return None when this conversation is not an interview."""
    row = await conn.fetchrow(
        f"""
        select c.id, c.sender_id, c.receiver_id, c.status = 'interviewing' as is_open,
            c.concern, c.question, {label_of("c.receiver_id", "c.sender_id")} as founder_label,
            (select name from users where id = c.sender_id) as founder_name,
            candidate.name as candidate_name, candidate.experience as candidate_experience
        from connections c join conversations i on i.connection_id = c.id
        join users candidate on candidate.id = c.receiver_id where i.id = $1
        """,
        conversation_id,
    )
    if row is None:
        return None
    return Interview(
        connection_id=row["id"],
        is_open=row["is_open"],
        founder_name=row["founder_name"],
        candidate_name=row["candidate_name"],
        candidate_experience=row["candidate_experience"],
        founder_label=row["founder_label"],
        still_unknown=row["concern"],
        first_question=row["question"],
        founder=await _get_last_confirmed(conn, row["sender_id"]),
        candidate=await _get_last_confirmed(conn, row["receiver_id"]),
    )


async def find_open(conn: asyncpg.Connection, connection_id: UUID) -> UUID | None:
    """The interview of a connection, or None when it is over or has not started."""
    return await conn.fetchval(
        """
        select i.id from conversations i join connections c on c.id = i.connection_id
        where c.id = $1 and c.status = 'interviewing'
        """,
        connection_id,
    )


async def find_finished(conn: asyncpg.Connection, connection_id: UUID) -> UUID | None:
    return await conn.fetchval(
        "select id from conversations where connection_id = $1 and status = 'completed'",
        connection_id,
    )


async def _get_last_confirmed(conn: asyncpg.Connection, user_id: UUID) -> dict[Topic, str]:
    """While someone edits their profile, only the shared copy still has what they confirmed."""
    if summaries := await get_confirmed_summaries(conn, user_id):
        return summaries
    shared = await shared_profile_model.get(conn, user_id)
    return shared.summaries if shared else {}


async def save_result(
    conn: asyncpg.Connection,
    connection_id: UUID,
    alignment: Alignment,
    founder_summary: str,
    candidate_summary: str,
) -> None:
    """The request may have closed while the agent was thinking, and then it stays closed."""
    await conn.execute(
        """
        update connections set status = 'interviewed', alignment = $2, interview_summary = $3,
            receiver_interview_summary = $4
        where id = $1 and status = 'interviewing'
        """,
        connection_id,
        alignment,
        founder_summary,
        candidate_summary,
    )
