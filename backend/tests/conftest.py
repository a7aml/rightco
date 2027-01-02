import asyncio
import json
import os
import re
from collections.abc import AsyncIterator
from pathlib import Path

os.environ.update(
    OPENAI_API_KEY="test-key",
    OPENAI_MODEL="gpt-6-luna",
    OPENAI_REASONING_EFFORT="low",
    OPENAI_TRANSCRIBE_MODEL="gpt-transcribe",
    MOCK_AI="false",
    DAILY_SPEND_LIMIT_USD="0.30",
    DEMO_RESERVED_USD="0",
    # Most tests play both people. The tests of Sample people turn this on.
    SAMPLE_PEOPLE_ANSWER="false",
    DATABASE_URL="postgresql://unused",
    FRONTEND_URLS="http://localhost:5173",
    JWT_SECRET="test-secret-that-is-only-used-in-tests",
)

import asyncpg
import httpx2
import pytest
from alembic import command
from alembic.config import Config

from app import database
from app.main import app
from app.schemas.agent import AgentTurn
from app.schemas.cofounder import MatchList, UnknownCheck
from app.schemas.knowledge import KnownTopic, Topic
from app.schemas.shared_profile import SharedTexts
from app.services.openai_service import OpenAIFailure

TEST_DATABASE_URL = os.environ.get("TEST_DATABASE_URL")
FRONTEND_HEADERS = {"Origin": "http://localhost:5173", "X-Requested-With": "rightco"}
PASSWORD = "mock horse battery staple"
ALEMBIC_INI = Path(__file__).parent.parent / "alembic.ini"


def new_browser() -> httpx2.AsyncClient:
    # The refresh cookie is Secure, so it is only sent back over HTTPS.
    return httpx2.AsyncClient(
        transport=httpx2.ASGITransport(app=app), base_url="https://test", headers=FRONTEND_HEADERS
    )


async def sign_up(
    browser: httpx2.AsyncClient, email: str = "mock@example.com", name: str = "Mock Person"
) -> httpx2.Response:
    body = {"name": name, "email": email, "password": PASSWORD, "accepts_privacy": True}
    response = await browser.post("/api/auth/signup", json=body)
    if response.status_code == 201:
        browser.headers["Authorization"] = f"Bearer {response.json()['access_token']}"
    return response


NOT_ANSWERED = UnknownCheck(line=None, answer="NO", replacement=None)


class FakeOpenAI:
    """Returns queued turns and records what it was asked."""

    def __init__(self) -> None:
        self.results: list[AgentTurn | MatchList | Exception] = []
        self.calls: list[dict] = []
        # Checks of what is still unknown, apart from the other calls. They find nothing by default.
        self.checks: list[UnknownCheck | Exception] = []
        self.check_calls: list[dict] = []
        self.during_call = None
        self.transcript: str | Exception = "I run a bakery"
        self.recordings: list[tuple] = []

    async def generate(self, instructions, data, output_type, on_progress, note=None, kind="reply"):
        call = {"instructions": instructions, "data": data, "note": note, "kind": kind}
        if output_type is UnknownCheck:
            self.check_calls.append(call)
            check = self.checks.pop(0) if self.checks else NOT_ANSWERED
            if isinstance(check, Exception):
                raise check
            return check
        self.calls.append(call)
        if self.during_call:
            await self.during_call()
        if output_type is SharedTexts and not self.results:
            return rewrite_for_others(data)
        result = self.results.pop(0) if self.results else OpenAIFailure()
        if isinstance(result, Exception):
            raise result
        fields = result.model_dump(mode="json")
        reply = fields.pop("reply", "")
        for end in range(1, len(reply) + 1):
            on_progress({**fields, "reply": reply[:end]})
        return result

    async def transcribe(self, *recording):
        self.recordings.append(recording)
        if isinstance(self.transcript, Exception):
            raise self.transcript
        return self.transcript


def rewrite_for_others(data: str) -> SharedTexts:
    texts = json.loads(data[data.index("{") : data.rindex("}") + 1])["texts"]
    people = re.compile(r"\b(you|your|i|my|me|they)\b", re.IGNORECASE)
    return SharedTexts(
        texts=[{"topic": t, "text": people.sub("[name]", text)} for t, text in texts.items()]
    )


def make_turn(**changes) -> AgentTurn:
    defaults = {
        "handover": "none",
        "updated_topics": [],
        "new_contradictions": [],
        "resolved_contradictions": [],
        "user_wants_to_stop": False,
        "covered_topics": [],
        "next_move": "change_topic",
        "asked_topic": "story",
        "reply": "What makes you say that?",
    }
    return AgentTurn(**{**defaults, **changes})


def make_topics(understanding: str = "enough", questions_asked: int = 0) -> list[KnownTopic]:
    return [
        KnownTopic(
            topic=topic,
            facts=["a fact"],
            missing=[],
            summary="s",
            understanding=understanding,
            questions_asked=questions_asked,
        )
        for topic in Topic
    ]


@pytest.fixture(autouse=True)
def no_real_network(monkeypatch: pytest.MonkeyPatch) -> None:
    """A test that would reach OpenAI fails, instead of costing money."""

    async def refuse(_, request: httpx2.Request) -> None:
        pytest.fail(f"A test tried to reach {request.url.host}")

    monkeypatch.setattr(httpx2.AsyncHTTPTransport, "handle_async_request", refuse)


@pytest.fixture
def openai() -> FakeOpenAI:
    return FakeOpenAI()


@pytest.fixture
async def pool() -> AsyncIterator[asyncpg.Pool]:
    if not TEST_DATABASE_URL:
        pytest.skip("TEST_DATABASE_URL is not set")
    # A separate schema, so tests can never touch real tables.
    url = f"{TEST_DATABASE_URL}?search_path=rightco_test"
    pool = await database.create_pool(url)
    await pool.execute("drop schema if exists rightco_test cascade; create schema rightco_test")
    config = Config(ALEMBIC_INI, attributes={"database_url": url})
    await asyncio.to_thread(command.upgrade, config, "head")
    yield pool
    await pool.execute("drop schema rightco_test cascade")
    await pool.close()


@pytest.fixture
async def visitor(pool: asyncpg.Pool, openai: FakeOpenAI) -> AsyncIterator[httpx2.AsyncClient]:
    """Our frontend, before logging in."""
    app.state.pool = pool
    app.state.openai = app.state.demo_openai = openai
    async with new_browser() as browser:
        yield browser


@pytest.fixture
async def client(visitor: httpx2.AsyncClient) -> httpx2.AsyncClient:
    """Our frontend, logged in."""
    await sign_up(visitor)
    return visitor
