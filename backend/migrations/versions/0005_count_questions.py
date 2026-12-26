"""Count the questions asked about each topic"""

from alembic import op

revision = "0005"
down_revision = "0004"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("alter table topics add column questions_asked smallint not null default 0")


def downgrade() -> None:
    op.execute("alter table topics drop column questions_asked")
