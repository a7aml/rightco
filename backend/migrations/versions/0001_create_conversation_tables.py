"""Create the conversation tables"""

from alembic import op

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None

TABLES = ["conversations", "messages", "topics", "contradictions", "rate_limits"]

STATEMENTS = [
    """
    create table conversations (
        id uuid primary key default gen_random_uuid(),
        status text not null default 'active' check (status in ('active', 'stopped', 'completed')),
        reply_started_at timestamptz,
        created_at timestamptz not null default now()
    )
    """,
    """
    create table messages (
        id bigint generated always as identity primary key,
        conversation_id uuid not null references conversations (id) on delete cascade,
        role text not null check (role in ('user', 'agent')),
        content text not null,
        created_at timestamptz not null default now()
    )
    """,
    """
    create index messages_conversation_idx on messages (conversation_id, id)
    """,
    """
    create table topics (
        conversation_id uuid not null references conversations (id) on delete cascade,
        topic text not null,
        understanding text not null check (understanding in ('none', 'partial', 'enough')),
        summary text not null,
        facts text[] not null,
        missing text[] not null,
        updated_at timestamptz not null default now(),
        primary key (conversation_id, topic)
    )
    """,
    """
    create table contradictions (
        id bigint generated always as identity primary key,
        conversation_id uuid not null references conversations (id) on delete cascade,
        first_statement text not null,
        second_statement text not null,
        resolution text,
        created_at timestamptz not null default now()
    )
    """,
    """
    create index contradictions_conversation_idx on contradictions (conversation_id, id)
    """,
    """
    create table rate_limits (
        client text not null,
        window_seconds integer not null,
        started_at timestamptz not null default now(),
        request_count integer not null default 1,
        primary key (client, window_seconds)
    )
    """,
]


def upgrade() -> None:
    for statement in STATEMENTS:
        op.execute(statement)
    # Supabase exposes public tables through its own API. With no policies, row level
    # security blocks that API, so only the backend's connection can read them.
    for table in [*TABLES, "alembic_version"]:
        op.execute(f"alter table {table} enable row level security")


def downgrade() -> None:
    for table in reversed(TABLES):
        op.execute(f"drop table {table}")
