"""Maya's ready answers. Only the visitor's side is written in advance, never the agent's."""

from app.schemas.conversation import Message
from app.schemas.knowledge import Topic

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
    "I am good at building apps alone, but I am bad at selling. I think a second developer could "
    "build more features with me. I still have not asked any cafe to pay."
)
GOALS = (
    "In five years, I want 500 cafes paying and a small, calm team. I have savings for 8 months, "
    "and I would split the company 50/50. I like direct feedback."
)
# Best answer first. The second one about time admits that the first one was not true.
PROFILE_ANSWERS = {
    Topic.STORY: [STORY],
    Topic.SKILLS: [NEED],
    Topic.PROJECT: [STORY],
    Topic.TIME: [TIME, REAL_TIME],
    Topic.STATED_NEED: [NEED],
    Topic.GOALS: [GOALS],
    Topic.MONEY: [GOALS],
    Topic.WORKING_STYLE: [GOALS],
}
# Used when the best answer has already been given. Every answer appears once.
PROFILE_ORDER = [STORY, TIME, REAL_TIME, NEED, GOALS]


def suggest(messages: list[Message]) -> str | None:
    """Maya's answer to the last question, which nobody has given yet in this conversation."""
    if not messages or messages[-1].role != "agent":
        return None
    given = {message.content for message in messages if message.role == "user"}
    if not given:
        return FIRST
    best = PROFILE_ANSWERS.get(messages[-1].asked_topic, [])
    return next((answer for answer in [*best, *PROFILE_ORDER] if answer not in given), None)
