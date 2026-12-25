"""Add users and logins, and give every conversation an owner"""

from alembic import op

revision = "0003"
down_revision = "0002"
branch_labels = None
depends_on = None

TABLES = ["users", "logins", "refresh_tokens"]

STATEMENTS = [
    """
    create table users (
        id uuid primary key default gen_random_uuid(),
        name text not null,
        email text not null unique check (email = lower(email)),
        password_hash text not null,
        created_at timestamptz not null default now()
    )
    """,
    """
    create table logins (
        id uuid primary key default gen_random_uuid(),
        user_id uuid not null references users (id) on delete cascade,
        created_at timestamptz not null default now()
    )
    """,
    "create index logins_user_idx on logins (user_id)",
    """
    create table refresh_tokens (
        token_hash bytea primary key,
        login_id uuid not null references logins (id) on delete cascade,
        expires_at timestamptz not null,
        used_at timestamptz
    )
    """,
    "create index refresh_tokens_login_idx on refresh_tokens (login_id)",
    # Anonymous conversations nobody wrote in. If any other exists, the next statement fails
    # and nothing changes, so real words are never deleted here.
    """
    delete from conversations c where not exists (
        select 1 from messages where conversation_id = c.id and role = 'user'
    )
    """,
    """
    alter table conversations
        add column user_id uuid not null references users (id) on delete cascade
    """,
    "create index conversations_user_idx on conversations (user_id, created_at desc)",
]


def upgrade() -> None:
    for statement in STATEMENTS:
        op.execute(statement)
    for table in TABLES:
        op.execute(f"alter table {table} enable row level security")


def downgrade() -> None:
    op.execute("alter table conversations drop column user_id")
    for table in reversed(TABLES):
        op.execute(f"drop table {table}")
