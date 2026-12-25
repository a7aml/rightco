"""Record when the user confirmed their profile"""

from alembic import op

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("alter table conversations add column profile_confirmed_at timestamptz")


def downgrade() -> None:
    op.execute("alter table conversations drop column profile_confirmed_at")
