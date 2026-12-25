import pytest

from app.services import rate_limit_service, voice_service
from app.services.openai_service import OpenAIFailure

WEBM = {"Content-Type": "audio/webm;codecs=opus"}


@pytest.fixture
async def url(client) -> str:
    conversation = (await client.post("/api/conversations")).json()["id"]
    return f"/api/conversations/{conversation}/transcription"


async def test_a_recording_becomes_text_and_nothing_is_saved(client, openai, url, pool):
    response = await client.post(url, content=b"sound", headers=WEBM)
    assert response.status_code == 200
    assert response.json() == {"content": "I run a bakery"}
    assert openai.recordings == [(b"sound", "voice.webm", "audio/webm")]
    assert await pool.fetchval("select count(*) from messages") == 1


@pytest.mark.parametrize(
    ("content", "content_type", "status"),
    [
        (b"", "audio/webm", 422),
        (b"x", "text/html", 415),
        (b"x", "", 415),
        (b"xxxx", "audio/mp4", 413),
    ],
)
async def test_bad_recordings_never_reach_openai(
    client, openai, url, monkeypatch, content, content_type, status
):
    monkeypatch.setattr(voice_service, "MAX_AUDIO_BYTES", 3)
    response = await client.post(url, content=content, headers={"Content-Type": content_type})
    assert response.status_code == status
    assert openai.recordings == []


@pytest.mark.parametrize(
    ("transcript", "status"), [("  ", 422), ("x" * 4001, 422), (OpenAIFailure(), 503)]
)
async def test_an_unusable_transcript_is_a_simple_error(client, openai, url, transcript, status):
    openai.transcript = transcript
    response = await client.post(url, content=b"sound", headers=WEBM)
    assert response.status_code == status
    assert set(response.json()) == {"error"}


async def test_a_finished_conversation_takes_no_recordings(client, openai, url, pool):
    await pool.execute("update conversations set status = 'completed'")
    assert (await client.post(url, content=b"sound", headers=WEBM)).status_code == 409
    assert openai.recordings == []


async def test_recordings_are_limited_per_user(client, url, monkeypatch):
    monkeypatch.setitem(rate_limit_service.LIMITS, "recordings-user", {60: 1})
    codes = [(await client.post(url, content=b"sound", headers=WEBM)).status_code for _ in range(2)]
    assert codes == [200, 429]
