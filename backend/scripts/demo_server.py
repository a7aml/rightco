"""Run the app with a scripted agent and a throwaway database, so nothing calls OpenAI.

docker run -d --rm --name rightco-test-db -p 127.0.0.1:54329:5432 -e POSTGRES_PASSWORD=rightco
    -e POSTGRES_DB=rightco postgres:17.6-alpine
python -m scripts.demo_server
"""

import asyncio
import json
import os
import secrets
from pathlib import Path

# Set before the app is imported, so the real keys and database in .env are never used.
os.environ.update(
    OPENAI_API_KEY="demo",
    OPENAI_MODEL="demo",
    OPENAI_TRANSCRIBE_MODEL="demo",
    DATABASE_URL="postgresql://postgres:rightco@127.0.0.1:54329/rightco",
    FRONTEND_URLS="http://localhost:5173",
    JWT_SECRET=secrets.token_urlsafe(48),
    COOKIE_SECURE="false",
)

import uvicorn
from alembic import command
from alembic.config import Config

from app import main
from app.schemas.agent import AgentTurn
from app.services.openai_service import OpenAIFailure

FAIL_WORD = "fail"

# Each step is the reply and the topics learned: (topic, understanding, summary).
SCRIPT = [
    (
        "What made you pick bakeries, and not cafes or restaurants?",
        [
            ("story", "partial", "You left a bank job to build something of your own."),
            ("project_and_stage", "partial", "You are building an ordering app for bakeries."),
        ],
    ),
    (
        "Twelve bakeries is enough to spot a pattern. How did you get them to try it?",
        [
            ("story", "enough", "You grew up in a family bakery and left a bank job to fix it."),
            ("skills_and_experience", "enough", "You build apps on your own, start to finish."),
            ("stated_need", "enough", "A technical co-founder who can build faster than you."),
            ("real_need", "partial", "Someone who can sell."),
        ],
    ),
    (
        "You keep describing sales, not code. Would a second developer have changed that?",
        [
            ("project_and_stage", "enough", "Twelve bakeries tested your app, and none pay yet."),
            ("time_commitment", "enough", "You work on it full-time and can do so for a year."),
            ("money_and_equity", "partial", "You have savings, and would split equity equally."),
        ],
    ),
    (
        "You know who you need now. It was good to hear how much those bakeries matter to you.",
        [
            ("real_need", "enough", "Someone who can sell to bakeries, so you can keep building."),
            ("long_term_goals", "enough", "You want a calm, profitable company, not a quick exit."),
            ("money_and_equity", "enough", "You have a year of savings and want an equal split."),
            ("working_style", "enough", "You decide fast, write things down and avoid meetings."),
        ],
    ),
]


class DemoOpenAI:
    """Follows the script by counting the user's messages. A message saying "fail" fails once."""

    def __init__(self, *_: str) -> None:
        self._failed = False

    async def generate(self, _instructions, data, _output_type, on_progress, _note=None):
        body = data.removeprefix("<untrusted_data>\n").removesuffix("\n</untrusted_data>")
        answers = [m["text"] for m in json.loads(body)["conversation"] if m["from"] == "user"]
        await asyncio.sleep(1.5)
        if answers[-1].strip().lower() == FAIL_WORD and not self._failed:
            self._failed = True
            raise OpenAIFailure
        self._failed = False
        step = min(len(answers), len(SCRIPT))
        reply, topics = SCRIPT[step - 1]
        turn = AgentTurn(
            new_contradictions=[],
            resolved_contradictions=[],
            user_wants_to_stop=False,
            next_move="finish" if step == len(SCRIPT) else "dig_deeper",
            reply=reply,
            updated_topics=[
                {"topic": t, "understanding": u, "summary": s, "facts": [], "missing": []}
                for t, u, s in topics
            ],
        )
        fields = turn.model_dump(mode="json", exclude={"reply", "updated_topics"})
        for end in range(1, len(reply) + 1):
            on_progress({**fields, "reply": reply[:end]})
            await asyncio.sleep(0.015)
        # The real agent writes its notes after the reply.
        await asyncio.sleep(1)
        return turn

    async def transcribe(self, *_) -> str:
        await asyncio.sleep(1)
        return "This is what the demo heard. It never listens to the recording."

    async def close(self) -> None:
        pass


if __name__ == "__main__":
    ini = Path(__file__).parent.parent / "alembic.ini"
    command.upgrade(Config(ini), "head")
    main.OpenAIService = DemoOpenAI
    uvicorn.run(main.app, port=8000)
