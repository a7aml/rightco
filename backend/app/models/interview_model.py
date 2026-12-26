from uuid import UUID

import asyncpg

from app.models.cofounder_model import get_confirmed_summaries
from app.schemas.interview import Interview, InterviewResult


async def get_interview(conn: asyncpg.Connection, conversation_id: UUID) -> Interview | None:
    """Return None when this conversation is not an interview."""
    row = await conn.fetchrow(
        """
        select c.id, c.sender_id, c.receiver_id, c.status = 'interviewing' as is_open
        from connections c join conversations i on i.connection_id = c.id where i.id = $1
        """,
        conversation_id,
    )
    if row is None:
        return None
    return Interview(
        connection_id=row["id"],
        is_open=row["is_open"],
        founder=await get_confirmed_summaries(conn, row["sender_id"]) or {},
        candidate=await get_confirmed_summaries(conn, row["receiver_id"]) or {},
    )


async def save_result(
    conn: asyncpg.Connection, connection_id: UUID, result: InterviewResult
) -> None:
    """The request may have closed while the agent was thinking, and then it stays closed."""
    await conn.execute(
        """
        update connections set status = 'interviewed', alignment = $2, interview_summary = $3
        where id = $1 and status = 'interviewing'
        """,
        connection_id,
        result.alignment,
        result.summary,
    )
