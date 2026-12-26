"""Add mock people, co-founder suggestions and connections"""

from alembic import op

revision = "0006"
down_revision = "0005"
branch_labels = None
depends_on = None

TABLES = ["suggestions", "connections"]

STATEMENTS = [
    "alter table users add column is_mock boolean not null default false",
    "create index users_mock_idx on users (id) where is_mock",
    "alter table ai_calls drop constraint ai_calls_kind_check",
    """
    alter table ai_calls add constraint ai_calls_kind_check
        check (kind in ('reply', 'correction', 'transcription', 'search'))
    """,
    """
    create table suggestions (
        user_id uuid not null references users (id) on delete cascade,
        person_id uuid not null references users (id) on delete cascade,
        position smallint not null,
        reason text not null,
        concern text not null,
        introduction text not null,
        primary key (user_id, person_id)
    )
    """,
    "create index suggestions_person_idx on suggestions (person_id)",
    """
    create table connections (
        id uuid primary key default gen_random_uuid(),
        sender_id uuid not null references users (id) on delete cascade,
        receiver_id uuid not null references users (id) on delete cascade,
        introduction text not null,
        status text not null default 'pending'
            check (status in ('pending', 'accepted', 'declined', 'closed')),
        created_at timestamptz not null default now(),
        check (sender_id <> receiver_id)
    )
    """,
    # One connection for two people, whoever sent it.
    """
    create unique index connections_pair_idx on connections
        (least(sender_id, receiver_id), greatest(sender_id, receiver_id))
    """,
    "create index connections_sender_idx on connections (sender_id, created_at desc)",
    "create index connections_receiver_idx on connections (receiver_id, created_at desc)",
]


def upgrade() -> None:
    for statement in STATEMENTS:
        op.execute(statement)
    for table in TABLES:
        op.execute(f"alter table {table} enable row level security")


def downgrade() -> None:
    for table in TABLES:
        op.execute(f"drop table {table}")
    op.execute("delete from ai_calls where kind = 'search'")
    op.execute("alter table ai_calls drop constraint ai_calls_kind_check")
    op.execute(
        """
        alter table ai_calls add constraint ai_calls_kind_check
            check (kind in ('reply', 'correction', 'transcription'))
        """
    )
    op.execute("alter table users drop column is_mock")
