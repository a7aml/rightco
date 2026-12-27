"""Keep the text other people read, match texts for both sides and what was read in a chat"""

from alembic import op

revision = "0010"
down_revision = "0009"
branch_labels = None
depends_on = None

STATEMENTS = [
    # Money has its own column, because only a co-founder may read it.
    """
    create table shared_profiles (
        user_id uuid primary key references users (id) on delete cascade,
        summaries jsonb not null,
        money_summary text not null,
        updated_at timestamptz not null default now()
    )
    """,
    "alter table shared_profiles enable row level security",
    "alter table suggestions add column user_brings text, add column person_brings text",
    # Older connections have no texts for both sides. Their interview summary is for both people.
    """
    alter table connections
        add column sender_brings text,
        add column receiver_brings text,
        add column receiver_interview_summary text,
        add column sender_read_id bigint not null default 0,
        add column receiver_read_id bigint not null default 0
    """,
    "alter table ai_calls drop constraint ai_calls_kind_check",
    """
    alter table ai_calls add constraint ai_calls_kind_check
        check (kind in ('reply', 'correction', 'transcription', 'search', 'share'))
    """,
]


def upgrade() -> None:
    for statement in STATEMENTS:
        op.execute(statement)


def downgrade() -> None:
    op.execute("delete from ai_calls where kind = 'share'")
    op.execute("alter table ai_calls drop constraint ai_calls_kind_check")
    op.execute(
        """
        alter table ai_calls add constraint ai_calls_kind_check
            check (kind in ('reply', 'correction', 'transcription', 'search'))
        """
    )
    op.execute(
        """
        alter table connections
            drop column sender_brings, drop column receiver_brings,
            drop column receiver_interview_summary,
            drop column sender_read_id, drop column receiver_read_id
        """
    )
    op.execute("alter table suggestions drop column user_brings, drop column person_brings")
    op.execute("drop table shared_profiles")
