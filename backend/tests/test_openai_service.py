import json

import httpx2
import pytest
from openai import AsyncOpenAI

from app.schemas.agent import AgentTurn
from app.services.openai_service import OpenAIFailure, OpenAIService
from tests.conftest import make_turn


def service_returning(text: str, requests: list[dict], effort: str = "") -> OpenAIService:
    def handle(request: httpx2.Request) -> httpx2.Response:
        requests.append(json.loads(request.content))
        return httpx2.Response(
            200, text=event_stream(text), headers={"content-type": "text/event-stream"}
        )

    service = OpenAIService("test-key", "test-model", "test-voice-model", effort)
    service._client = AsyncOpenAI(
        api_key="test-key",
        http_client=httpx2.AsyncClient(transport=httpx2.MockTransport(handle)),
    )
    return service


def event_stream(text: str) -> str:
    """The events OpenAI sends for one message, split into two pieces."""
    message = {"id": "m", "type": "message", "role": "assistant"}
    done = {"type": "output_text", "text": text, "annotations": []}
    response = {"id": "r", "object": "response", "status": "in_progress", "output": []}
    place = {"item_id": "m", "output_index": 0, "content_index": 0}
    half = len(text) // 2
    finished = {**message, "status": "completed", "content": [done]}
    events = [
        {"type": "response.created", "response": response},
        {
            "type": "response.output_item.added",
            "output_index": 0,
            "item": {**message, "status": "in_progress", "content": []},
        },
        {"type": "response.content_part.added", **place, "part": {**done, "text": ""}},
        {"type": "response.output_text.delta", **place, "delta": text[:half], "logprobs": []},
        {"type": "response.output_text.delta", **place, "delta": text[half:], "logprobs": []},
        {"type": "response.output_text.done", **place, "text": text, "logprobs": []},
        {"type": "response.content_part.done", **place, "part": done},
        {"type": "response.output_item.done", "output_index": 0, "item": finished},
        {
            "type": "response.completed",
            "response": {**response, "status": "completed", "output": [finished]},
        },
    ]
    return "".join(
        f"event: {event['type']}\ndata: {json.dumps({**event, 'sequence_number': number})}\n\n"
        for number, event in enumerate(events)
    )


async def test_sends_a_strict_schema_and_parses_the_answer():
    requests: list[dict] = []
    progress: list[dict] = []
    turn = make_turn()
    service = service_returning(turn.model_dump_json(), requests)
    result = await service.generate("rules", "data", AgentTurn, progress.append, "note")
    assert result == turn
    assert progress[-1] == turn.model_dump(mode="json")
    assert len(progress) == 2
    request = requests[0]
    assert request["instructions"] == "rules"
    assert request["store"] is False
    assert request["stream"] is True
    assert request["text"]["format"]["strict"] is True
    assert [message["role"] for message in request["input"]] == ["user", "developer"]


@pytest.mark.parametrize("text", ["not json", '{"reply": "hi"}'])
async def test_output_that_breaks_the_schema_is_rejected(text):
    with pytest.raises(OpenAIFailure):
        await service_returning(text, []).generate("rules", "data", AgentTurn, print)


@pytest.mark.parametrize(("effort", "sent"), [("none", {"effort": "none"}), ("", None)])
async def test_reasoning_effort_is_sent_only_when_set(effort, sent):
    requests: list[dict] = []
    service = service_returning(make_turn().model_dump_json(), requests, effort)
    await service.generate("rules", "data", AgentTurn, print)
    assert requests[0].get("reasoning") == sent


def transcriber(handle) -> OpenAIService:
    service = OpenAIService("test-key", "test-model", "test-voice-model")
    service._client = AsyncOpenAI(
        api_key="test-key",
        max_retries=0,
        http_client=httpx2.AsyncClient(transport=httpx2.MockTransport(handle)),
    )
    return service


async def test_a_recording_is_sent_to_the_voice_model():
    requests: list[httpx2.Request] = []

    def handle(request: httpx2.Request) -> httpx2.Response:
        requests.append(request)
        return httpx2.Response(200, json={"text": "I run a bakery"})

    text = await transcriber(handle).transcribe(b"sound", "voice.webm", "audio/webm")
    assert text == "I run a bakery"
    assert requests[0].url.path == "/v1/audio/transcriptions"
    for part in (b"test-voice-model", b'filename="voice.webm"', b"sound", b"languages"):
        assert part in requests[0].content


async def test_a_failed_transcription_is_reported():
    with pytest.raises(OpenAIFailure):
        await transcriber(lambda _: httpx2.Response(500)).transcribe(
            b"x", "voice.webm", "audio/webm"
        )
