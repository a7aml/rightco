"""Add the interview between agreeing to a request and becoming co-founders"""

from alembic import op

revision = "0007"
down_revision = "0006"
branch_labels = None
depends_on = None

STATEMENTS = [
    "alter table connections drop constraint connections_status_check",
    """
    alter table connections
        add constraint connections_status_check check (status in (
            'pending', 'interviewing', 'interviewed', 'accepted', 'declined', 'rejected', 'closed'
        )),
        add column alignment text check (alignment in ('aligned', 'partly', 'not_aligned')),
        add column interview_summary text
    """,
    # An interview is a conversation that belongs to the person who received the request.
    """
    alter table conversations add column connection_id uuid unique
        references connections (id) on delete cascade
    """,
]


def upgrade() -> None:
    for statement in STATEMENTS:
        op.execute(statement)


def downgrade() -> None:
    op.execute("delete from conversations where connection_id is not null")
    op.execute("alter table conversations drop column connection_id")
    op.execute(
        """
        update connections set status = 'closed'
        where status in ('interviewing', 'interviewed', 'rejected')
        """
    )
    op.execute("alter table connections drop constraint connections_status_check")
    op.execute(
        """
        alter table connections
            add constraint connections_status_check
                check (status in ('pending', 'accepted', 'declined', 'closed')),
            drop column alignment, drop column interview_summary
        """
    )
