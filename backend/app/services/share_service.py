import re

from app.schemas.knowledge import Topic
from app.schemas.shared_profile import SharedProfile, SharedTexts
from app.services.data_block import build_data_block
from app.services.openai_service import OpenAIFailure, OpenAIService
from app.services.search_service import PRIVATE_TOPIC, hide_private
from app.services.share_prompt import SHARE_INSTRUCTIONS
from app.services.wording import fill_name, find_wording_problem

MAX_ATTEMPTS = 2
ADDRESSES_READER = re.compile(r"\b(you|your|yours|yourself|i|my|me)\b", re.IGNORECASE)


async def rewrite(openai: OpenAIService, name: str, summaries: dict[Topic, str]) -> SharedProfile:
    """Write the profile the way other people read it, without telling the model the name."""
    written = {topic: text for topic, text in summaries.items() if text.strip()}
    data = build_data_block({"texts": written})
    note = None
    for _ in range(MAX_ATTEMPTS):
        result = await openai.generate(
            SHARE_INSTRUCTIONS, data, SharedTexts, lambda _: None, note, kind="share"
        )
        problem = find_problem(written, result)
        if problem is None:
            texts = {item.topic: fill_name(item.text, name) for item in result.texts}
            return SharedProfile(
                summaries=hide_private(texts), money_summary=texts.get(PRIVATE_TOPIC, "")
            )
        note = f"Your previous attempt was rejected: {problem} Write all texts again."
    raise OpenAIFailure


def find_problem(written: dict[Topic, str], result: SharedTexts) -> str | None:
    if sorted(item.topic for item in result.texts) != sorted(written):
        return "return exactly one text for each topic you received."
    texts = [item.text for item in result.texts]
    if any(ADDRESSES_READER.search(text) for text in texts):
        return 'never write "you" or "I".'
    if any(not _numbers(item.text) <= _numbers(written[item.topic]) for item in result.texts):
        return "every number must already be in the text of the same topic."
    # Everyone can read the other topics, so nothing may slip into them from the private one.
    private = _long_words(written.get(PRIVATE_TOPIC, ""))
    if any(private & (_long_words(i.text) - _long_words(written[i.topic])) for i in result.texts):
        return f"a topic contains something that only {PRIVATE_TOPIC} says."
    return find_wording_problem(*texts)


def _long_words(text: str) -> set[str]:
    return set(re.findall(r"[a-z]{5,}", text.lower()))


def _numbers(text: str) -> set[str]:
    return set(re.findall(r"\d+", text))
