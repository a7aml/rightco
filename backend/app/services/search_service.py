from uuid import UUID

import asyncpg

from app.errors import AppError
from app.models import cofounder_model, connection_model, label_model, user_model
from app.schemas.cofounder import Candidate, Match, MatchList
from app.schemas.knowledge import Topic
from app.services import unknown_service
from app.services.data_block import build_data_block
from app.services.openai_service import OpenAIFailure, OpenAIService
from app.services.search_prompt import SEARCH_INSTRUCTIONS
from app.services.wording import (
    ANY_FOUNDER,
    NAME,
    WORDING_RULE,
    fill_name,
    find_wording_problem,
    hide_identity,
)

# More than there are Sample people, so nobody is left out by chance.
MAX_CANDIDATES = 250
MAX_SUGGESTIONS = 2
MAX_ATTEMPTS = 2
# Nobody else sees it, so it must not reach the texts the model writes about people.
PRIVATE_TOPIC = Topic.MONEY


async def search(pool: asyncpg.Pool, openai: OpenAIService, user_id: UUID) -> None:
    """Let the model pick the best people, without holding a connection while it thinks."""
    async with pool.acquire() as conn:
        profile = await cofounder_model.get_confirmed_summaries(conn, user_id)
        if profile is None:
            raise AppError(409, "Please confirm your profile first.")
        candidates = await cofounder_model.list_candidates(conn, user_id, MAX_CANDIDATES)
        user_name = await user_model.get_name(conn, user_id)
    if not candidates:
        raise AppError(409, "There is nobody new to suggest right now.")
    try:
        user = describe(profile, user_name)
        found = await _find_matches(openai, user, candidates)
    except OpenAIFailure as error:
        raise AppError(503, "The search did not work just now. Please try again.") from error
    people = [candidates[match.number - 1] for match in found.matches]
    checked = await unknown_service.check_all(
        openai,
        user,
        [(m, _describe_candidate(p)) for m, p in zip(found.matches, people, strict=True)],
    )
    matches = [
        (person.id, _save_form(match)) for person, match in zip(people, checked, strict=True)
    ]
    async with pool.acquire() as conn, conn.transaction():
        await connection_model.lock_users(conn, user_id)
        await cofounder_model.replace_suggestions(conn, user_id, matches)
        await label_model.assign(conn, user_id, [person.id for person in people])


async def _find_matches(
    openai: OpenAIService, profile: dict[str, str], candidates: list[Candidate]
) -> MatchList:
    count = min(MAX_SUGGESTIONS, len(candidates))
    data = build_data_block(
        {
            "user": profile,
            "people": [
                {"number": number, **_describe_candidate(candidate)}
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
            ) or _find_introduction_problem(found)
            if problem is None:
                return found
        else:
            problem = (
                f"return exactly {count} different people, "
                f"with numbers from 1 to {len(candidates)}."
            )
        note = f"Your previous attempt was rejected: {problem}"
    raise OpenAIFailure


def _find_introduction_problem(found: MatchList) -> str | None:
    """Without these words, the reader takes the work of the sender for their own."""
    if all("a founder" in match.introduction.lower() for match in found.matches):
        return None
    return 'every introduction must call the sender "a founder".'


def _save_form(match: Match) -> Match:
    """The introduction is read by both people. Every other text keeps a place for the letter."""
    return match.model_copy(update={"introduction": fill_name(match.introduction, ANY_FOUNDER)})


def _describe_candidate(candidate: Candidate) -> dict[str, str]:
    return describe(candidate.summaries, candidate.name, candidate.experience)


def describe(
    summaries: dict[Topic, str], name: str, experience: str | None = None, label: str = NAME
) -> dict[str, str]:
    """Everything the model may know about a person, with a label instead of the name."""
    texts = {t: hide_identity(text, name, label) for t, text in hide_private(summaries).items()}
    return {**texts, "experience": experience} if experience else texts


def hide_private(summaries: dict[Topic, str]) -> dict[Topic, str]:
    return {topic: text for topic, text in summaries.items() if topic != PRIVATE_TOPIC}
