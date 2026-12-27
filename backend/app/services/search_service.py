from uuid import UUID

import asyncpg

from app.errors import AppError
from app.models import cofounder_model, connection_model, user_model
from app.schemas.cofounder import Candidate, Match, MatchList
from app.schemas.knowledge import Topic
from app.services.data_block import build_data_block
from app.services.openai_service import OpenAIFailure, OpenAIService
from app.services.search_prompt import SEARCH_INSTRUCTIONS
from app.services.wording import WORDING_RULE, fill_name, find_wording_problem

MAX_CANDIDATES = 100
MAX_SUGGESTIONS = 5
MAX_ATTEMPTS = 2
# Shown only to co-founders, so it must not reach the texts the model writes about people.
PRIVATE_TOPIC = Topic.MONEY


async def search(pool: asyncpg.Pool, openai: OpenAIService, user_id: UUID) -> None:
    """Let the model pick the best people, without holding a connection while it thinks."""
    async with pool.acquire() as conn:
        profile = await cofounder_model.get_confirmed_summaries(conn, user_id)
        if profile is None:
            raise AppError(409, "Please confirm your profile first.")
        if await connection_model.has_cofounder(conn, user_id):
            raise AppError(409, "You already have a co-founder.")
        candidates = await cofounder_model.list_candidates(conn, user_id, MAX_CANDIDATES)
        user_name = await user_model.get_name(conn, user_id)
    if not candidates:
        raise AppError(409, "There is nobody new to suggest right now.")
    try:
        found = await _find_matches(openai, profile, candidates)
    except OpenAIFailure as error:
        raise AppError(503, "The search did not work just now. Please try again.") from error
    people = [candidates[match.number - 1] for match in found.matches]
    matches = [
        (person.id, _fill_names(match, user_name, person.name))
        for person, match in zip(people, found.matches, strict=True)
    ]
    async with pool.acquire() as conn, conn.transaction():
        await connection_model.lock_users(conn, user_id)
        await cofounder_model.replace_suggestions(conn, user_id, matches)


async def _find_matches(
    openai: OpenAIService, profile: dict[Topic, str], candidates: list[Candidate]
) -> MatchList:
    count = min(MAX_SUGGESTIONS, len(candidates))
    data = build_data_block(
        {
            "user": hide_private(profile),
            "people": [
                {"number": number, **hide_private(candidate.summaries)}
                for number, candidate in enumerate(candidates, start=1)
            ],
        }
    )
    note = None
    for _ in range(MAX_ATTEMPTS):
        found = await openai.generate(
            SEARCH_INSTRUCTIONS.format(count=count, wording=WORDING_RULE),
            data,
            MatchList,
            lambda _: None,
            note,
            kind="search",
        )
        numbers = {match.number for match in found.matches}
        is_known = numbers <= set(range(1, len(candidates) + 1))
        if is_known and len(numbers) == len(found.matches) == count:
            problem = find_wording_problem(
                *[text for m in found.matches for text in m.model_dump(exclude={"number"}).values()]
            )
            if problem is None:
                return found
        else:
            problem = (
                f"return exactly {count} different people, "
                f"with numbers from 1 to {len(candidates)}."
            )
        note = f"Your previous attempt was rejected: {problem}"
    raise OpenAIFailure


def _fill_names(match: Match, user_name: str, person_name: str) -> Match:
    """The introduction is read by the person, so its placeholder stands for the user."""
    texts = {
        field: fill_name(text, user_name if field == "introduction" else person_name)
        for field, text in match.model_dump(exclude={"number"}).items()
    }
    return match.model_copy(update=texts)


def hide_private(summaries: dict[Topic, str]) -> dict[Topic, str]:
    return {topic: text for topic, text in summaries.items() if topic != PRIVATE_TOPIC}
