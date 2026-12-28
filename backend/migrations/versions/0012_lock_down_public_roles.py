"""Take the rights of Supabase's public roles away, and forget the old request counters"""

from alembic import op

revision = "0012"
down_revision = "0011"
branch_labels = None
depends_on = None

# Row level security already blocks these roles. Without rights, one mistake in it opens nothing.
# They only exist in Supabase, so elsewhere this does nothing.
REVOKE_PUBLIC_ROLES = """
    do $$
    declare
        role_name text;
        kind text;
    begin
        for role_name in
            select rolname from pg_roles where rolname in ('anon', 'authenticated')
        loop
            foreach kind in array array['tables', 'sequences', 'functions'] loop
                execute format('revoke all on all %s in schema %I from %I',
                    kind, current_schema(), role_name);
                execute format('alter default privileges in schema %I revoke all on %s from %I',
                    current_schema(), kind, role_name);
            end loop;
        end loop;
    end $$
"""


def upgrade() -> None:
    op.execute(REVOKE_PUBLIC_ROLES)
    # They hold readable IP addresses. The new ones do not.
    op.execute("delete from rate_limits")


def downgrade() -> None:
    """Nothing to undo: the app never needs those rights."""
