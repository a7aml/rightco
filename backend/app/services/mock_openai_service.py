import asyncio
import json
import re
from collections.abc import Callable
from typing import Any

from app.schemas.agent import AgentTurn
from app.schemas.cofounder import MatchList, UnknownCheck
from app.schemas.interview import InterviewTurn, SampleInterview
from app.schemas.shared_profile import SharedTexts
from app.services.openai_service import OpenAIFailure
from app.services.search_service import MAX_SUGGESTIONS
from app.services.wording import FORBIDDEN, NAME, OTHER, SEEKER

FAIL_WORD = "fail"
CHANGE_WORDS = "change my"
# A word in the answer -> the handover and the reply.
HANDOVERS = {
    "hopeless": (
        "distress",
        "Test mode: I am sorry it is this hard. You do not have to carry it alone.",
    ),
    "threatened": ("danger", "Test mode: I am sorry that happened. Your safety comes first."),
    "legal advice": ("professional_advice", "Test mode: I cannot advise on that."),
}

# Each step is the reply, the topic it asks about and what was learned:
# (topic, understanding, summary).
SCRIPT = [
    (
        "What happened that made you pick cafes, and what did you give up to start this?",
        "story",
        [
            ("story", "partial", "You left a bank job to build something of your own."),
            ("project_and_stage", "partial", "You are building a stock app for cafes."),
        ],
    ),
    (
        "Fourteen cafes is enough to spot a pattern. Walk me through how you got the first one: "
        "what did you do yourself, and where did you get stuck?",
        "skills_and_experience",
        [
            ("story", "enough", "You grew up in a family cafe and left a bank job to fix it."),
            ("skills_and_experience", "enough", "You build apps on your own, start to finish."),
            ("stated_need", "enough", "A second developer who can build faster with you."),
            ("real_need", "partial", "Someone who can sell."),
        ],
    ),
    (
        "You keep describing sales, not code. Picture your co-founder's first month: what would "
        "they take over from you, and why that first?",
        "stated_need",
        [
            ("project_and_stage", "enough", "Fourteen cafes tested your app, and none pay yet."),
            ("time_commitment", "enough", "You work on it full-time and can do so for a year."),
            ("money_and_equity", "partial", "You have savings, and would split equity equally."),
        ],
    ),
    (
        "You know who you need now. It was good to hear how much those cafes matter to you.",
        None,
        [
            ("real_need", "enough", "Someone who can sell to cafes, so you can keep building."),
            ("long_term_goals", "enough", "You want a calm, profitable company, not a quick exit."),
            ("money_and_equity", "enough", "You have a year of savings and want an equal split."),
            ("working_style", "enough", "You decide fast, write things down and avoid meetings."),
        ],
    ),
]


INTERVIEW_QUESTIONS = [
    "Test mode: tell me about the last time you disagreed with someone you worked with. What was "
    "it about, who decided, and how did it end?",
    "Test mode: say you both start next month. What salary do you need, what could you put in, and "
    "how would you split ownership?",
]

INTERVIEW_RESULT = {
    "alignment": "partly",
    "summary": f"Test mode: {SEEKER} can give 20 hours a week. {OTHER} can give 15 hours a week "
    f"until spring. {OTHER} would talk to cafe owners. {SEEKER} would keep building the app. They "
    "still need to talk about money.",
}


class MockOpenAIService:
    """Free scripted answers for testing by hand. A message saying "fail" fails once.

    Once the profile is finished, "change my commitment to 10 hours a week" changes that topic.
    "hopeless", "threatened" and "legal advice" show how it hands over to a person.
    """

    def __init__(self) -> None:
        self._failed = False

    async def generate(
        self,
        _instructions: str,
        data: str,
        output_type: type[AgentTurn]
        | type[MatchList]
        | type[InterviewTurn]
        | type[SharedTexts]
        | type[SampleInterview]
        | type[UnknownCheck],
        on_progress: Callable[[dict[str, Any]], None],
        _note: str | None = None,
        **_,
    ) -> AgentTurn | MatchList | InterviewTurn | SharedTexts | SampleInterview | UnknownCheck:
        body = data.removeprefix("<untrusted_data>\n").removesuffix("\n</untrusted_data>")
        known = json.loads(body)
        if output_type is MatchList:
            await asyncio.sleep(1.5)
            return _build_matches(len(known["people"]))
        if output_type is UnknownCheck:
            await asyncio.sleep(1)
            return UnknownCheck(line=None, answer="NO", replacement=None)
        if output_type is SharedTexts:
            await asyncio.sleep(1)
            return _build_shared_texts(known["texts"])
        if output_type is SampleInterview:
            await asyncio.sleep(3)
            return _build_sample_interview()
        is_interview = output_type is InterviewTurn
        chat = known["OTHER ANSWERS" if is_interview else "conversation"]
        answers = [m["text"] for m in chat if m["from"] != "agent"]
        await asyncio.sleep(1.5)
        if answers[-1].strip().lower() == FAIL_WORD and not self._failed:
            self._failed = True
            raise OpenAIFailure
        self._failed = False
        if is_interview:
            turn = _build_interview_turn(len(answers))
        else:
            is_known = all(t["understanding"] == "enough" for t in known["known_topics"])
            turn = _build_turn(min(len(answers), len(SCRIPT)), known["contradictions"])
            if is_known:
                turn = _build_later_turn(turn, answers[-1])
        turn = _hand_over(turn, answers[-1])
        fields = turn.model_dump(mode="json", exclude={"reply", "updated_topics", "result"})
        for end in range(1, len(turn.reply) + 1):
            on_progress({**fields, "reply": turn.reply[:end]})
            await asyncio.sleep(0.015)
        # The real agent writes its notes after the reply.
        await asyncio.sleep(1)
        return turn

    async def transcribe(self, *_) -> str:
        await asyncio.sleep(1)
        return "This is what test mode heard. It never listens to the recording."

    async def close(self) -> None:
        pass


def _build_matches(people: int) -> MatchList:
    texts = {
        "reason": f"Test mode: {NAME} sells to small shops every day, and you do not.",
        "concern": f"Test mode: We do not know if {NAME} would leave a job when cafes pay.",
        "question": "Test mode: what would have to happen before you leave your job for this?",
        "introduction": "Test mode: A founder built a stock app for cafes. Nobody pays yet. You "
        "sell to small shops, so you could help. Would you answer a few questions?",
        "user_brings": "Test mode: a finished stock app that fourteen cafes tested",
        "person_brings": "Test mode: years of selling to small shops in person",
    }
    numbers = range(1, min(people, MAX_SUGGESTIONS) + 1)
    return MatchList(matches=[{"number": number, **texts} for number in numbers])


def _build_shared_texts(texts: dict[str, str]) -> SharedTexts:
    """Simple replacements. Some verbs end up wrong, which is fine for a test."""
    replacements = [
        (r"\b(you|i) are\b", f"{NAME} is"),
        (r"\b(you|i) have\b", f"{NAME} has"),
        (r"\b(you|i) (want|build|decide|work)\b", rf"{NAME} \2s"),
        (r"\b(your|my)\b", f"{NAME}'s"),
        (r"\b(you|yours|yourself|i|me)\b", NAME),
        (FORBIDDEN.pattern, NAME),
    ]
    for old, new in replacements:
        texts = {t: re.sub(old, new, text, flags=re.IGNORECASE) for t, text in texts.items()}
    return SharedTexts(texts=[{"topic": topic, "text": text} for topic, text in texts.items()])


def _build_sample_interview() -> SampleInterview:
    return SampleInterview(
        first_answer="Test mode: I can give 15 hours a week until spring, and 30 after that.",
        more=[
            {
                "question": INTERVIEW_QUESTIONS[1],
                "answer": "Test mode: no salary for six months, and an equal split.",
            }
        ],
        result=INTERVIEW_RESULT,
    )


def _build_interview_turn(answers: int) -> InterviewTurn:
    if answers <= len(INTERVIEW_QUESTIONS):
        return InterviewTurn(
            handover="none",
            next_move="ask",
            asked_topic=None,
            reply=INTERVIEW_QUESTIONS[answers - 1],
            result=None,
        )
    return InterviewTurn(
        handover="none",
        next_move="finish",
        asked_topic=None,
        reply="Test mode: thank you, that was very clear. You will both get a short summary now.",
        result=INTERVIEW_RESULT,
    )


def _hand_over(turn: AgentTurn | InterviewTurn, answer: str) -> AgentTurn | InterviewTurn:
    for word, (handover, reply) in HANDOVERS.items():
        if word in answer.lower():
            if handover == "professional_advice":
                reply = f"{reply} {turn.reply}"
            return turn.model_copy(update={"handover": handover, "reply": reply})
    return turn


def _build_later_turn(turn: AgentTurn, answer: str) -> AgentTurn:
    """The profile is finished, so the script must not write over it again."""
    changes = {"next_move": "finish", "asked_topic": None, "updated_topics": []}
    changes["reply"] = "Test mode: your profile stays as it is. Tell me when something changes."
    if CHANGE_WORDS in answer.lower():
        amount = answer.partition(" to ")[2][:100] or "fewer hours"
        summary = f"You can work on it {amount}."
        topic = {"topic": "time_commitment", "understanding": "enough", "summary": summary}
        changes["updated_topics"] = [{**topic, "facts": [summary], "missing": []}]
        changes["reply"] = "Test mode: I changed your commitment. Does the rest still fit?"
    return AgentTurn.model_validate({**turn.model_dump(), **changes})


def _build_turn(step: int, contradictions: list[dict[str, Any]]) -> AgentTurn:
    # Every topic so far, so the script can also finish a conversation that began for real.
    topics = {
        topic: (level, text) for _, _, learned in SCRIPT[:step] for topic, level, text in learned
    }
    is_last = step == len(SCRIPT)
    reply, asked_topic, _ = SCRIPT[step - 1]
    return AgentTurn(
        handover="none",
        new_contradictions=[],
        resolved_contradictions=[
            {"id": c["id"], "resolution": "Resolved in test mode."}
            for c in contradictions
            if is_last and c["resolution"] is None
        ],
        user_wants_to_stop=False,
        covered_topics=[],
        next_move="finish" if is_last else "change_topic",
        asked_topic=asked_topic,
        reply=reply,
        updated_topics=[
            {"topic": t, "understanding": level, "summary": text, "facts": [], "missing": []}
            for t, (level, text) in topics.items()
        ],
    )
