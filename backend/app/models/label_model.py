from uuid import UUID

import asyncpg


def label_of(viewer: str, person: str) -> str:
    """SQL for the letter one person has for one viewer. Names never leave the database.

    Both arguments are SQL written by us, never values from a request.
    """
    return f"""
        coalesce((
            select 'Founder ' || case when number > 26 then chr(64 + (number - 1) / 26) else '' end
                || chr(65 + (number - 1) % 26)
            from founder_labels where viewer_id = {viewer} and person_id = {person}
        ), 'A founder')
    """


async def assign(conn: asyncpg.Connection, viewer_id: UUID, person_ids: list[UUID]) -> None:
    """Give new people the next letters. The viewer must be locked, so no letter is used twice."""
    await conn.execute(
        """
        insert into founder_labels (viewer_id, person_id, number)
        select $1, person_id, row_number() over (order by place) + (
            select coalesce(max(number), 0) from founder_labels where viewer_id = $1
        )
        from unnest($2::uuid[]) with ordinality as p (person_id, place)
        where not exists (
            select 1 from founder_labels l where l.viewer_id = $1 and l.person_id = p.person_id
        )
        """,
        viewer_id,
        person_ids,
    )
