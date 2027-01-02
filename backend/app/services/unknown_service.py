import asyncio

from app.schemas.cofounder import Match, Unknown, UnknownCheck
from app.services.data_block import build_data_block
from app.services.openai_service import OpenAIFailure, OpenAIService
from app.services.unknown_prompt import UNKNOWN_INSTRUCTIONS
from app.services.wording import find_wording_problem

MAX_CHECKS = 2
# True for any two people who have never worked together, so it can never contradict a profile.
GENERAL = Unknown(
    concern="We do not know how you two would work together day to day.",
    question="Tell me about the last time you disagreed with someone you worked with. What was it "
    "about, and how did you decide?",
)


async def check_all(
    openai: OpenAIService, user: dict[str, str], found: list[tuple[Match, dict[str, str]]]
) -> list[Match]:
    """Make sure that no profile answers what we call unknown. Each match has its profile."""
    return await asyncio.gather(*[_check(openai, user, *pair) for pair in found])


async def _check(
    openai: OpenAIService, user: dict[str, str], match: Match, person: dict[str, str]
) -> Match:
    unknown = Unknown(concern=match.concern, question=match.question)
    try:
        for _ in range(MAX_CHECKS):
            data = {"user": user, "person": person, "still_unknown": unknown.concern}
            check = await openai.generate(
                UNKNOWN_INSTRUCTIONS,
                build_data_block(data),
                UnknownCheck,
                lambda _: None,
                kind="check",
            )
            if check.answer == "NO":
                return match.model_copy(update=unknown.model_dump())
            unknown = check.replacement
            if unknown is None or find_wording_problem(unknown.concern, unknown.question):
                break
    except OpenAIFailure:
        # The search itself worked, and the general text is always right.
        pass
    return match.model_copy(update=GENERAL.model_dump())
