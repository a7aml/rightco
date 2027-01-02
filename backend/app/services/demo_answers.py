"""Maya's ready answers. Only the visitor's side is written in advance, never the agent's."""

from functools import lru_cache
from pathlib import Path

from app.schemas.conversation import Message
from app.schemas.demo import DemoStart
from app.schemas.knowledge import Topic

START_FILE = Path(__file__).parent.parent / "data" / "demo_start.json"

FIRST = (
    "I have an idea: a stock app for small cafes. I built a first version alone, and 14 cafes "
    "tested it. Nobody pays yet. I think I need a second developer."
)
STORY = (
    "I worked in a cafe as a student, and we always ran out of milk. I walked into cafes near my "
    "home and asked them to try the app for free. I never asked anyone to pay, because I hate "
    "selling."
)
TIME = "I work on it full-time, next to my 40-hour bank job."
REAL_TIME = (
    "You are right. It is really 20 hours a week, in the evenings and on weekends. I can keep "
    "this up for a year."
)
NEED = (
    "I think a second developer could build more features with me. But I still have not asked any "
    "cafe to pay."
)
GOALS = (
    "In five years, I want 500 cafes paying and a small, calm team. I have savings for 8 months, "
    "and I would split the company 50/50. I like direct feedback."
)
# Best answer first. The second one about time admits that the first one was not true.
PROFILE_ANSWERS = {
    Topic.STORY: [STORY],
    Topic.SKILLS: [STORY],
    Topic.PROJECT: [STORY],
    Topic.TIME: [TIME, REAL_TIME],
    Topic.STATED_NEED: [NEED],
    Topic.GOALS: [GOALS],
    Topic.MONEY: [GOALS],
    Topic.WORKING_STYLE: [GOALS],
}
# Used when the best answer has already been given. Every answer appears once.
PROFILE_ORDER = [STORY, TIME, REAL_TIME, NEED, GOALS]

INTERVIEW_ANSWERS = {
    Topic.TIME: [
        "I can give 20 hours a week, in the evenings and on weekends, next to my bank job. I can "
        "keep this up for a year."
    ],
    Topic.MONEY: [
        "My bank job pays my bills, so I do not need a salary in the first year. I would split the "
        "company equally."
    ],
    Topic.WORKING_STYLE: [
        "I like direct feedback and short written notes. When we disagree, the person who owns "
        "that part decides, and we look at the result two weeks later."
    ],
    Topic.SKILLS: [
        "I built my stock app alone, from the first screen to the last bug. 14 cafes tested it, "
        "and I fixed what they reported within days."
    ],
    Topic.GOALS: [
        "In five years, I want a small, calm team and customers who stay. I do not want to sell "
        "the company quickly."
    ],
    Topic.STORY: [
        "I worked in a cafe as a student, and we always ran out of milk. I like solving small "
        "daily problems like that with simple software."
    ],
    Topic.STATED_NEED: [
        "I need someone who likes talking to customers and asking them to pay. I would build the "
        "product."
    ],
}
INTERVIEW_ORDER = [answers[0] for answers in INTERVIEW_ANSWERS.values()]


@lru_cache
def read_start() -> DemoStart:
    return DemoStart.model_validate_json(START_FILE.read_text(encoding="utf-8"))


def suggest(messages: list[Message], is_interview: bool) -> str | None:
    """Maya's answer to the last question, which nobody has given yet in this conversation."""
    if not messages or messages[-1].role != "agent":
        return None
    given = {message.content for message in messages if message.role == "user"}
    if not given:
        return _first_answer(messages[-1].content) if is_interview else FIRST
    answers = INTERVIEW_ANSWERS if is_interview else PROFILE_ANSWERS
    order = INTERVIEW_ORDER if is_interview else PROFILE_ORDER
    best = answers.get(messages[-1].asked_topic, [])
    return next((answer for answer in [*best, *order] if answer not in given), None)


def _first_answer(opening: str) -> str | None:
    """The opening of an interview ends with a question from the waiting request."""
    return next(
        (r.answer for r in read_start().requests if opening.endswith(r.question)),
        INTERVIEW_ORDER[0],
    )
