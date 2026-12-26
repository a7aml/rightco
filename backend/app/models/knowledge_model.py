from uuid import UUID

import asyncpg

from app.schemas.agent import AgentTurn
from app.schemas.knowledge import Knowledge, Topic


async def create_topics(
    conn: asyncpg.Connection, conversation_id: UUID, asked_topic: Topic
) -> None:
    await conn.execute(
        """
        insert into topics
            (conversation_id, topic, understanding, summary, facts, missing, questions_asked)
        select $1, topic, 'none', '', '{}', '{}', (topic = $3)::int
        from unnest($2::text[]) as topic
        """,
        conversation_id,
        list(Topic),
        asked_topic,
    )


async def copy_knowledge(conn: asyncpg.Connection, old_id: UUID, new_id: UUID) -> None:
    """Give a new chat everything the agent knows from the old one."""
    await conn.execute(
        """
        insert into topics
            (conversation_id, topic, understanding, summary, facts, missing, questions_asked)
        select $2, topic, understanding, summary, facts, missing, questions_asked
        from topics where conversation_id = $1
        """,
        old_id,
        new_id,
    )
    await conn.execute(
        """
        insert into contradictions
            (conversation_id, first_statement, second_statement, resolution)
        select $2, first_statement, second_statement, resolution
        from contradictions where conversation_id = $1 order by id
        """,
        old_id,
        new_id,
    )


async def get_knowledge(conn: asyncpg.Connection, conversation_id: UUID) -> Knowledge:
    knowledge = await conn.fetchval(
        """
        select json_build_object(
            'topics', (
                select coalesce(json_agg(t), '[]') from (
                    select topic, facts, missing, summary, understanding, questions_asked
                    from topics where conversation_id = $1
                ) t
            ),
            'contradictions', (
                select coalesce(json_agg(c order by c.id), '[]') from (
                    select id, first_statement, second_statement, resolution
                    from contradictions where conversation_id = $1
                ) c
            )
        )
        """,
        conversation_id,
    )
    return Knowledge.model_validate_json(knowledge)


async def save_learning(conn: asyncpg.Connection, conversation_id: UUID, turn: AgentTurn) -> None:
    if turn.updated_topics:
        await conn.executemany(
            """
            update topics set understanding = $3, summary = $4, facts = $5, missing = $6,
                updated_at = now()
            where conversation_id = $1 and topic = $2
            """,
            [
                (conversation_id, t.topic, t.understanding, t.summary, t.facts, t.missing)
                for t in turn.updated_topics
            ],
        )
    if turn.counted_topic:
        await conn.execute(
            """
            update topics set questions_asked = questions_asked + 1
            where conversation_id = $1 and topic = $2
            """,
            conversation_id,
            turn.counted_topic,
        )
    if turn.new_contradictions:
        await conn.executemany(
            """
            insert into contradictions (conversation_id, first_statement, second_statement)
            values ($1, $2, $3)
            """,
            [
                (conversation_id, c.first_statement, c.second_statement)
                for c in turn.new_contradictions
            ],
        )
    if turn.resolved_contradictions:
        await conn.executemany(
            "update contradictions set resolution = $3 where conversation_id = $1 and id = $2",
            [(conversation_id, c.id, c.resolution) for c in turn.resolved_contradictions],
        )
