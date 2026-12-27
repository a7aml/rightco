"""Let two co-founders write to each other"""

from alembic import op

revision = "0009"
down_revision = "0008"
branch_labels = None
depends_on = None

STATEMENTS = [
    """
    create table direct_messages (
        id bigint generated always as identity primary key,
        connection_id uuid not null references connections (id) on delete cascade,
        sender_id uuid not null references users (id) on delete cascade,
        content text not null,
        created_at timestamptz not null default now()
    )
    """,
    "create index direct_messages_connection_idx on direct_messages (connection_id, id)",
    "create index direct_messages_sender_idx on direct_messages (sender_id)",
    "alter table direct_messages enable row level security",
]


def upgrade() -> None:
    for statement in STATEMENTS:
        op.execute(statement)


def downgrade() -> None:
    op.execute("drop table direct_messages")
