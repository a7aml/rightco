"""Mark the temporary accounts of the demo, and remember what each question is about"""

from alembic import op

revision = "0014"
down_revision = "0013"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("alter table users add column is_demo boolean not null default false")
    op.execute("create index users_demo_idx on users (created_at) where is_demo")
    op.execute("alter table messages add column asked_topic text")


def downgrade() -> None:
    """Without the mark, nothing would ever delete the temporary accounts."""
    op.execute("delete from users where is_demo")
    op.execute("alter table messages drop column asked_topic")
    op.execute("alter table users drop column is_demo")
