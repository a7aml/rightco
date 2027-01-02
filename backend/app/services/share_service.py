import re

from app.schemas.knowledge import Topic
from app.schemas.shared_profile import SharedProfile, SharedTexts
from app.services.data_block import build_data_block
from app.services.openai_service import OpenAIFailure, OpenAIService
from app.services.search_service import hide_private
from app.services.share_prompt import SHARE_INSTRUCTIONS
from app.services.wording import find_wording_problem, hide_identity

MAX_ATTEMPTS = 2
SPEAKS_TO_SOMEONE = re.compile(r"\b(you|your|yours|yourself|i|my|me)\b", re.IGNORECASE)


async def rewrite(openai: OpenAIService, name: str, summaries: dict[Topic, str]) -> SharedProfile:
    """Write the profile the way other people read it, without the name and without Money."""
    written = {
        topic: hide_identity(text, name)
        for topic, text in hide_private(summaries).items()
        if text.strip()
    }
    data = build_data_block({"texts": written})
    note = None
    for _ in range(MAX_ATTEMPTS):
        result = await openai.generate(
            SHARE_INSTRUCTIONS, data, SharedTexts, lambda _: None, note, kind="share"
        )
        problem = find_problem(written, result)
        if problem is None:
            return SharedProfile(summaries={item.topic: item.text for item in result.texts})
        note = f"Your previous attempt was rejected: {problem} Write all texts again."
    raise OpenAIFailure


def find_problem(written: dict[Topic, str], result: SharedTexts) -> str | None:
    if sorted(item.topic for item in result.texts) != sorted(written):
        return "return exactly one text for each topic you received."
    texts = [item.text for item in result.texts]
    if any(SPEAKS_TO_SOMEONE.search(text) for text in texts):
        return 'never write "you" or "I".'
    if any(not _numbers(item.text) <= _numbers(written[item.topic]) for item in result.texts):
        return "every number must already be in the text of the same topic."
    return find_wording_problem(*texts)


def _numbers(text: str) -> set[str]:
    return set(re.findall(r"\d+", text))
