import json

import httpx2
import pytest
from openai import AsyncOpenAI

from app.schemas.agent import AgentTurn
from app.services.openai_service import OpenAIFailure, OpenAIService
from tests.conftest import make_turn


def service_returning(text: str, requests: list[dict]) -> OpenAIService:
    def handle(request: httpx2.Request) -> httpx2.Response:
        requests.append(json.loads(request.content))
        content = [{"type": "output_text", "text": text, "annotations": []}]
        message = {
            "id": "m",
            "type": "message",
            "role": "assistant",
            "status": "completed",
            "content": content,
        }
        return httpx2.Response(
            200, json={"id": "r", "object": "response", "status": "completed", "output": [message]}
        )

    service = OpenAIService("test-key", "test-model")
    service._client = AsyncOpenAI(
        api_key="test-key",
        http_client=httpx2.AsyncClient(transport=httpx2.MockTransport(handle)),
    )
    return service


async def test_sends_a_strict_schema_and_parses_the_answer():
    requests: list[dict] = []
    turn = make_turn()
    service = service_returning(turn.model_dump_json(), requests)
    assert await service.generate("rules", "data", AgentTurn, "note") == turn
    request = requests[0]
    assert request["instructions"] == "rules"
    assert request["store"] is False
    assert request["text"]["format"]["strict"] is True
    assert [message["role"] for message in request["input"]] == ["user", "developer"]


@pytest.mark.parametrize("text", ["not json", '{"reply": "hi"}'])
async def test_output_that_breaks_the_schema_is_rejected(text):
    with pytest.raises(OpenAIFailure):
        await service_returning(text, []).generate("rules", "data", AgentTurn)
