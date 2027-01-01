"""Hide names behind letters, keep what is still unknown, and need a yes from both people"""

from alembic import op

revision = "0013"
down_revision = "0012"
branch_labels = None
depends_on = None


def first_name(user: str) -> str:
    """A pattern for the first name, which older texts contain."""
    return rf"'\m' || regexp_replace(split_part({user}.name, ' ', 1), '(\W)', '\\\1', 'g') || '\M'"


def hide(text: str, user: str) -> str:
    return f"regexp_replace({text}, {first_name(user)}, '[name]', 'g')"


def hide_sender(text: str, user: str) -> str:
    at_start = rf"'(^|[.!?] )' || {first_name(user)}"
    return rf"""
        regexp_replace(regexp_replace({text}, {at_start}, '\1This founder', 'g'),
            {first_name(user)}, 'this founder', 'g')
    """


STATEMENTS = [
    """
    create table founder_labels (
        viewer_id uuid not null references users (id) on delete cascade,
        person_id uuid not null references users (id) on delete cascade,
        number integer not null,
        primary key (viewer_id, person_id),
        unique (viewer_id, number)
    )
    """,
    "alter table founder_labels enable row level security",
    "create index founder_labels_person_idx on founder_labels (person_id)",
    """
    insert into founder_labels (viewer_id, person_id, number)
    select viewer, person, row_number() over (
        partition by viewer order by min(since), min(place), person
    )
    from (
        select sender_id as viewer, receiver_id as person, created_at as since, 0 as place
        from connections
        union all select receiver_id, sender_id, created_at, 0 from connections
        union all select user_id, person_id, now(), position from suggestions
    ) known group by viewer, person
    """,
    "alter table suggestions add column question text",
    """
    alter table connections
        add column concern text,
        add column question text,
        add column sender_yes boolean not null default false,
        add column receiver_yes boolean not null default false
    """,
    "update connections set sender_yes = true, receiver_yes = true where status = 'accepted'",
    # Nobody is there to click for a Sample person, so a finished interview would wait forever.
    """
    update connections c set receiver_yes = true from users u
    where u.id = c.receiver_id and u.is_mock and c.status = 'interviewed'
    """,
    f"""
    update suggestions s set reason = {hide("reason", "p")}, concern = {hide("concern", "p")},
        introduction = {hide_sender("introduction", "u")}
    from users u, users p where u.id = s.user_id and p.id = s.person_id
    """,
    f"""
    update connections c set introduction = {hide_sender("introduction", "s")},
        -- The oldest summaries were one text for both people, so they can hold both names.
        receiver_interview_summary =
            {hide(hide("coalesce(receiver_interview_summary, interview_summary)", "s"), "r")},
        interview_summary = {hide(hide("interview_summary", "r"), "s")}
    from users s, users r where s.id = c.sender_id and r.id = c.receiver_id
    """,
    f"""
    update shared_profiles p set summaries = {hide("summaries::text", "u")}::jsonb
    from users u where u.id = p.user_id
    """,
    f"""
    update messages m set content = regexp_replace(content, {first_name("s")}, 'A founder', 'g')
    from conversations i, connections c, users s
    where i.id = m.conversation_id and c.id = i.connection_id and s.id = c.sender_id
        and m.role = 'agent'
    """,
    # Nobody else can read money details any more, so there is no copy for others.
    "alter table shared_profiles drop column money_summary",
]


def upgrade() -> None:
    for statement in STATEMENTS:
        op.execute(statement)


def downgrade() -> None:
    """The names in older texts are not put back."""
    op.execute("alter table shared_profiles add column money_summary text not null default ''")
    op.execute(
        """
        alter table connections drop column concern, drop column question,
            drop column sender_yes, drop column receiver_yes
        """
    )
    op.execute("alter table suggestions drop column question")
    op.execute("drop table founder_labels")
