"""Add the experience line of Sample people, and count the checks of what is still unknown"""

from alembic import op

revision = "0015"
down_revision = "0014"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("alter table users add column experience text")
    op.execute("alter table ai_calls drop constraint ai_calls_kind_check")
    op.execute(
        """
        alter table ai_calls add constraint ai_calls_kind_check
            check (kind in ('reply', 'correction', 'transcription', 'search', 'share', 'check'))
        """
    )


def downgrade() -> None:
    op.execute("delete from ai_calls where kind = 'check'")
    op.execute("alter table ai_calls drop constraint ai_calls_kind_check")
    op.execute(
        """
        alter table ai_calls add constraint ai_calls_kind_check
            check (kind in ('reply', 'correction', 'transcription', 'search', 'share'))
        """
    )
    op.execute("alter table users drop column experience")
