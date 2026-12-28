"""Add reports for a human reviewer, privacy acceptance, handovers and ended connections"""

from alembic import op

revision = "0011"
down_revision = "0010"
branch_labels = None
depends_on = None

STATEMENTS = [
    # Only the script make_admin sets is_admin. No endpoint can.
    """
    alter table users
        add column is_admin boolean not null default false,
        add column privacy_accepted_at timestamptz
    """,
    """
    alter table messages add column handover text not null default 'none'
        check (handover in ('none', 'distress', 'danger', 'professional_advice'))
    """,
    "alter table connections drop constraint connections_status_check",
    """
    alter table connections add constraint connections_status_check check (status in (
        'pending', 'interviewing', 'interviewed', 'accepted',
        'declined', 'rejected', 'closed', 'ended'
    ))
    """,
    # A report outlives the account it is about, so nobody can erase a complaint by leaving.
    """
    create table reports (
        id bigint generated always as identity primary key,
        reporter_id uuid not null references users (id) on delete cascade,
        reported_id uuid references users (id) on delete set null,
        category text not null check (category in ('person', 'safety', 'ai', 'privacy', 'other')),
        details text not null,
        chat_copy jsonb not null default '[]',
        status text not null default 'received'
            check (status in ('received', 'in_review', 'solved')),
        answer text not null default '',
        created_at timestamptz not null default now()
    )
    """,
    "alter table reports enable row level security",
    "create index reports_reporter_idx on reports (reporter_id, id desc)",
    "create index reports_reported_idx on reports (reported_id)",
    "create index reports_open_idx on reports (id desc) where status <> 'solved'",
]


def upgrade() -> None:
    for statement in STATEMENTS:
        op.execute(statement)


def downgrade() -> None:
    op.execute("drop table reports")
    op.execute("update connections set status = 'closed' where status = 'ended'")
    op.execute("alter table connections drop constraint connections_status_check")
    op.execute(
        """
        alter table connections add constraint connections_status_check check (status in (
            'pending', 'interviewing', 'interviewed', 'accepted', 'declined', 'rejected', 'closed'
        ))
        """
    )
    op.execute("alter table messages drop column handover")
    op.execute("alter table users drop column is_admin, drop column privacy_accepted_at")
