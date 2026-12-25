"""Record what every OpenAI call costs"""

from alembic import op

revision = "0004"
down_revision = "0003"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(
        """
        create table ai_calls (
            id bigint generated always as identity primary key,
            kind text not null check (kind in ('reply', 'correction', 'transcription')),
            model text not null,
            input_tokens integer not null default 0,
            cached_tokens integer not null default 0,
            cache_write_tokens integer not null default 0,
            output_tokens integer not null default 0,
            audio_seconds numeric not null default 0,
            cost_usd numeric not null,
            created_at timestamptz not null default now()
        )
        """
    )
    op.execute("create index ai_calls_created_idx on ai_calls (created_at)")
    op.execute("alter table ai_calls enable row level security")


def downgrade() -> None:
    op.execute("drop table ai_calls")
