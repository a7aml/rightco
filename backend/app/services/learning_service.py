from uuid import UUID

import asyncpg

from app.models import knowledge_model, profile_change_model, profile_model
from app.schemas.agent import AgentTurn
from app.schemas.knowledge import Knowledge


async def save(
    conn: asyncpg.Connection,
    message_id: int,
    conversation_id: UUID,
    known: Knowledge,
    turn: AgentTurn,
) -> None:
    """Save what the agent learned, and remember what it changed in the profile.

    `known` is what the agent saw. A topic the user changed since then keeps the user's words.
    """
    seen = {topic.topic: topic.summary for topic in known.topics}
    knowledge = await knowledge_model.get_knowledge(conn, conversation_id)
    now = {topic.topic: topic for topic in knowledge.topics}
    # Keyed by topic, because the agent could return the same one twice.
    updates = {
        update.topic: update
        for update in turn.updated_topics
        if now[update.topic].summary == seen[update.topic]
    }
    changed = [
        (now[topic], update.summary)
        for topic, update in updates.items()
        if update.summary != now[topic].summary
    ]
    learned = turn.model_copy(update={"updated_topics": list(updates.values())})
    await knowledge_model.save_learning(conn, conversation_id, learned)
    if changed:
        await profile_model.clear_confirmation(conn, conversation_id)
    understood = [(old, summary) for old, summary in changed if old.understanding == "enough"]
    await profile_change_model.add_changes(conn, conversation_id, message_id, understood)
