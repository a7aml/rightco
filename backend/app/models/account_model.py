from uuid import UUID

import asyncpg

from app.models.cofounder_model import LABEL, with_label


async def export(conn: asyncpg.Connection, user_id: UUID) -> str:
    """Everything stored about the user, as JSON. Other people appear only as a letter."""
    return await conn.fetchval(
        f"""
        select json_build_object(
            'account', (
                select json_build_object('name', name, 'email', email, 'created_at', created_at,
                    'privacy_accepted_at', privacy_accepted_at)
                from users where id = $1
            ),
            'shared_profile', (
                select json_build_object('summaries',
                    replace(summaries::text, '[name]', 'this founder')::json,
                    'updated_at', updated_at)
                from shared_profiles where user_id = $1
            ),
            'conversations', (
                select coalesce(json_agg(json_build_object(
                    'kind',
                    case when c.connection_id is null then 'rightco_ai' else 'interview' end,
                    'created_at', c.created_at,
                    'messages', (
                        select coalesce(json_agg(json_build_object('from', role, 'text', content,
                            'handover', handover, 'created_at', created_at) order by id), '[]')
                        from messages where conversation_id = c.id
                    ),
                    'profile', (
                        select coalesce(json_agg(json_build_object('topic', topic,
                            'summary', summary, 'understanding', understanding,
                            'ai_notes', facts, 'ai_open_questions', missing)), '[]')
                        from topics where conversation_id = c.id
                    ),
                    'ai_contradictions', (
                        select coalesce(json_agg(json_build_object('first', first_statement,
                            'second', second_statement, 'resolution', resolution) order by id),
                            '[]')
                        from contradictions where conversation_id = c.id
                    )
                ) order by c.created_at), '[]')
                from conversations c where c.user_id = $1
            ),
            'suggestions', (
                select coalesce(json_agg(json_build_object('person', {LABEL},
                    'reason', {with_label("s.reason")},
                    'still_unknown', {
            with_label("s.concern")
        }, 'introduction', s.introduction) order by s.position),
                    '[]')
                from suggestions s join users u on u.id = s.person_id where s.user_id = $1
            ),
            'connections', (
                select coalesce(json_agg(json_build_object(
                    'person', {LABEL}, 'status', c.status, 'sent_by_you', c.sender_id = $1,
                    'introduction', c.introduction, 'created_at', c.created_at,
                    'interview_summary', {
            with_label('''case when c.sender_id = $1
                        then c.interview_summary else c.receiver_interview_summary end''')
        },
                    'messages_you_sent', (
                        select coalesce(json_agg(json_build_object('text', content,
                            'created_at', created_at) order by id), '[]')
                        from direct_messages where connection_id = c.id and sender_id = $1
                    )
                ) order by c.created_at), '[]')
                from connections c join users u
                    on u.id = case when c.sender_id = $1 then c.receiver_id else c.sender_id end
                where $1 in (c.sender_id, c.receiver_id)
            ),
            'reports', (
                select coalesce(json_agg(json_build_object('category', category,
                    'details', details, 'status', status, 'answer', answer,
                    'created_at', created_at) order by id), '[]')
                from reports where reporter_id = $1
            )
        )
        """,
        user_id,
    )
