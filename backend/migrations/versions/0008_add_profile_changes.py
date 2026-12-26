"""Remember what a chat changed in the profile, so the user can undo it"""

from alembic import op

revision = "0008"
down_revision = "0007"
branch_labels = None
depends_on = None

STATEMENTS = [
    """
    create table profile_changes (
        id bigint generated always as identity primary key,
        conversation_id uuid not null references conversations (id) on delete cascade,
        message_id bigint not null references messages (id) on delete cascade,
        topic text not null,
        old_summary text not null,
        old_understanding text not null,
        old_facts text[] not null,
        old_missing text[] not null,
        new_summary text not null,
        undone_at timestamptz
    )
    """,
    "create index profile_changes_message_idx on profile_changes (message_id)",
    "create index profile_changes_conversation_idx on profile_changes (conversation_id)",
    "alter table profile_changes enable row level security",
]


def upgrade() -> None:
    for statement in STATEMENTS:
        op.execute(statement)


def downgrade() -> None:
    op.execute("drop table profile_changes")
