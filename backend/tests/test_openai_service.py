import json

import httpx2
import pytest
from openai import AsyncOpenAI

from app.schemas.agent import AgentTurn
from app.schemas.spending import Usage
from app.services.openai_service import MAX_OUTPUT_TOKENS, OpenAIFailure, OpenAIService
from app.services.spending_service import Call
from tests.conftest import make_turn

USAGE = {
    "input_tokens": 3000,
    "input_tokens_details": {"cached_tokens": 2000, "cache_write_tokens": 0},
    "output_tokens": 700,
    "output_tokens_details": {"reasoning_tokens": 400},
    "total_tokens": 3700,
}


class FakeSpending:
    def __init__(self) -> None:
        self.reserved: list[tuple] = []
        self.settled: list[Usage] = []

    async def reserve(self, *call) -> Call:
        self.reserved.append(call)
        return Call(1, call[1])

    async def settle(self, _: Call, usage: Usage) -> None:
        self.settled.append(usage)


def new_service(spending: FakeSpending | None = None, effort: str = "") -> OpenAIService:
    return OpenAIService(
        "test-key", "gpt-6-luna", "gpt-transcribe", spending or FakeSpending(), effort
    )


def service_returning(
    text: str, requests: list[dict], effort: str = "", ending: str = "completed"
) -> OpenAIService:
    def handle(request: httpx2.Request) -> httpx2.Response:
        requests.append(json.loads(request.content))
        return httpx2.Response(
            200, text=event_stream(text, ending), headers={"content-type": "text/event-stream"}
        )

    service = new_service(effort=effort)
    service._client = AsyncOpenAI(
        api_key="test-key",
        http_client=httpx2.AsyncClient(transport=httpx2.MockTransport(handle)),
    )
    return service


def event_stream(text: str, ending: str) -> str:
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
            "type": f"response.{ending}",
            "response": {**response, "status": ending, "output": [finished], "usage": USAGE},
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
    fixed = request["input"][0]["content"][0]
    assert fixed["text"] == "rules"
    assert fixed["prompt_cache_breakpoint"] == {"mode": "explicit"}
    assert request["prompt_cache_options"] == {"mode": "explicit"}
    assert request["max_output_tokens"] == MAX_OUTPUT_TOKENS
    assert request["store"] is False
    assert request["stream"] is True
    assert request["text"]["format"]["strict"] is True
    roles = [message["role"] for message in request["input"]]
    assert roles == ["developer", "user", "developer"]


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


def service_answering(handle, spending: FakeSpending | None = None) -> OpenAIService:
    service = new_service(spending)
    service._client = AsyncOpenAI(
        api_key="test-key",
        max_retries=service._client.max_retries,
        http_client=httpx2.AsyncClient(transport=httpx2.MockTransport(handle)),
    )
    return service


async def test_a_recording_is_sent_to_the_voice_model():
    requests: list[httpx2.Request] = []
    usage = {"type": "duration", "seconds": 30}
    spending = FakeSpending()

    def handle(request: httpx2.Request) -> httpx2.Response:
        requests.append(request)
        return httpx2.Response(200, json={"text": "I run a bakery", "usage": usage})

    text = await service_answering(handle, spending).transcribe(
        b"sound", "voice.webm", "audio/webm"
    )
    assert text == "I run a bakery"
    assert spending.settled == [Usage(audio_seconds=30)]
    assert requests[0].url.path == "/v1/audio/transcriptions"
    for part in (b"gpt-transcribe", b'filename="voice.webm"', b"sound", b"languages"):
        assert part in requests[0].content


async def test_a_refused_call_is_free_and_never_repeated():
    requests: list[httpx2.Request] = []
    spending = FakeSpending()

    def refuse(request: httpx2.Request) -> httpx2.Response:
        requests.append(request)
        return httpx2.Response(500)

    service = service_answering(refuse, spending)
    with pytest.raises(OpenAIFailure):
        await service.transcribe(b"x", "voice.webm", "audio/webm")
    assert len(requests) == 1
    assert spending.settled == [Usage()]


@pytest.mark.parametrize("ending", ["completed", "incomplete"])
async def test_reasoning_is_counted_once_even_when_the_reply_is_cut_off(ending):
    service = service_returning(make_turn().model_dump_json(), [], ending=ending)
    answer = service.generate("rules", "data", AgentTurn, lambda _: None)
    if ending == "completed":
        await answer
    else:
        with pytest.raises(OpenAIFailure):
            await answer
    used = Usage(input_tokens=3000, cached_tokens=2000, output_tokens=700)
    assert service._spending.settled == [used]


async def test_a_lost_connection_keeps_the_reserved_cost():
    def lose(_: httpx2.Request) -> httpx2.Response:
        raise httpx2.ReadTimeout("lost")

    spending = FakeSpending()
    with pytest.raises(OpenAIFailure):
        await service_answering(lose, spending).generate("rules", "data", AgentTurn, print)
    assert len(spending.reserved) == 1
    assert spending.settled == []


async def test_a_test_that_reaches_the_real_api_fails():
    with pytest.raises(pytest.fail.Exception, match="api.openai.com"):
        await new_service().generate("rules", "data", AgentTurn, print)
