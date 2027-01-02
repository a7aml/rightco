import asyncio
import json
from decimal import Decimal
from types import SimpleNamespace

import pytest
from pydantic import ValidationError

from app.config import PUBLIC_JWT_SECRET, Settings
from app.errors import AppError
from app.main import app, create_openai
from app.models import ai_call_model
from app.schemas.spending import Usage
from app.services.mock_openai_service import SCRIPT, MockOpenAIService
from app.services.openai_service import OpenAIService
from app.services.prices import cost_of
from app.services.spending_service import SpendingService
from app.services.voice_service import MAX_AUDIO_BYTES

ONE_CENT = Usage(output_tokens=20_000)


def test_each_kind_of_token_has_its_own_price():
    usage = Usage(
        input_tokens=3_000_000,
        cached_tokens=1_000_000,
        cache_write_tokens=1_000_000,
        output_tokens=1_000_000,
    )
    assert cost_of("gpt-6-luna", usage) == Decimal("0.735")
    assert cost_of("gpt-transcribe", Usage(audio_seconds=30)) == Decimal("0.00225")


@pytest.mark.parametrize(
    ("name", "value"),
    [
        ("OPENAI_MODEL", "unknown"),
        ("OPENAI_TRANSCRIBE_MODEL", "unknown"),
        ("VERCEL", "1"),
        ("JWT_SECRET", PUBLIC_JWT_SECRET),
    ],
)
def test_unsafe_settings_stop_the_app(monkeypatch, name, value):
    monkeypatch.setenv("MOCK_AI", "true")
    Settings(_env_file=None)
    monkeypatch.setenv(name, value)
    with pytest.raises(ValidationError):
        Settings(_env_file=None)


async def test_the_real_cost_replaces_the_reserved_one(pool):
    spending = SpendingService(pool, Decimal("0.01"))
    call = await spending.reserve("reply", "gpt-6-luna", ONE_CENT)
    with pytest.raises(AppError):
        await spending.reserve("reply", "gpt-6-luna", Usage(output_tokens=1))
    await spending.settle(call, Usage(input_tokens=1000, output_tokens=1000))
    await spending.reserve("transcription", "gpt-transcribe", Usage(audio_seconds=60))
    costs = await ai_call_model.get_costs(pool)
    assert costs.today == costs.total == Decimal("0.0006") + Decimal("0.0045")
    assert costs.messages == 1


async def test_yesterdays_calls_do_not_count_today(pool):
    spending = SpendingService(pool, Decimal("0.01"))
    await spending.reserve("reply", "gpt-6-luna", ONE_CENT)
    await pool.execute("update ai_calls set created_at = now() - interval '1 day'")
    await spending.reserve("reply", "gpt-6-luna", ONE_CENT)
    costs = await ai_call_model.get_costs(pool)
    assert (costs.today, costs.total) == (Decimal("0.01"), Decimal("0.02"))


async def test_simultaneous_calls_cannot_pass_the_limit(pool):
    spending = SpendingService(pool, Decimal("0.02"))
    calls = [spending.reserve("reply", "gpt-6-luna", ONE_CENT) for _ in range(5)]
    results = await asyncio.gather(*calls, return_exceptions=True)
    assert sum(isinstance(result, AppError) for result in results) == 3


async def test_long_recordings_in_a_small_file_cannot_pass_the_limit(pool, monkeypatch):
    limit = Decimal("0.30")
    service = OpenAIService(
        "test-key", "gpt-6-luna", "gpt-transcribe", SpendingService(pool, limit)
    )
    audio = b"x" * MAX_AUDIO_BYTES
    # As long as this many bytes can be at the lowest bitrate of Opus.
    usage = SimpleNamespace(type="duration", seconds=len(audio) * 8 / 6000)

    async def answer(**_):
        return SimpleNamespace(text="Hi", usage=usage)

    monkeypatch.setattr(service._client.audio.transcriptions, "create", answer)
    calls = [service.transcribe(audio, "voice.webm", "audio/webm") for _ in range(15)]
    results = await asyncio.gather(*calls, return_exceptions=True)
    assert "Hi" in results
    assert any(isinstance(result, AppError) for result in results)
    assert (await ai_call_model.get_costs(pool)).today <= limit


async def test_at_the_limit_the_message_is_saved_and_openai_is_not_called(client, pool):
    spending = SpendingService(pool, Decimal(0))
    app.state.openai = OpenAIService("test-key", "gpt-6-luna", "gpt-transcribe", spending)
    url = f"/api/conversations/{(await client.post('/api/conversations')).json()['id']}"
    response = await client.post(f"{url}/messages", json={"content": "I run a bakery"})
    event = json.loads(response.text.splitlines()[-1])
    assert event["type"] == "error"
    assert "limit for today" in event["error"]
    assert (await client.get(url)).json()["messages"][-1]["content"] == "I run a bakery"
    recording = await client.post(
        f"{url}/transcription", content=b"sound", headers={"Content-Type": "audio/webm"}
    )
    assert recording.status_code == 503


async def test_test_mode_finishes_a_conversation_for_free(client, pool, monkeypatch):
    monkeypatch.setenv("MOCK_AI", "true")
    app.state.openai = create_openai(Settings(_env_file=None), pool, Decimal(1))
    assert isinstance(app.state.openai, MockOpenAIService)
    real_sleep = asyncio.sleep
    monkeypatch.setattr("app.services.mock_openai_service.asyncio.sleep", lambda _: real_sleep(0))
    url = f"/api/conversations/{(await client.post('/api/conversations')).json()['id']}"
    for _ in SCRIPT:
        response = await client.post(f"{url}/messages", json={"content": "Hi"})
    assert json.loads(response.text.splitlines()[-1])["reply"]["status"] == "completed"
    assert await pool.fetchval("select count(*) from ai_calls") == 0


@pytest.mark.parametrize("mock_ai", [True, False])
async def test_the_frontend_is_told_about_test_mode(client, monkeypatch, mock_ai):
    settings = Settings(_env_file=None).model_copy(update={"mock_ai": mock_ai})
    monkeypatch.setattr("app.services.auth_service.get_settings", lambda: settings)
    assert (await client.post("/api/auth/refresh")).json()["test_mode"] is mock_ai
