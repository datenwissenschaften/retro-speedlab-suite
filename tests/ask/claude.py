import json
from dataclasses import dataclass, field
from typing import Any

import anthropic
import httpx2

MODEL = "claude-haiku-4-5"
APPROVED = {"approved": True, "issues": ""}


def message(content: list[dict[str, Any]], stop_reason: str) -> dict[str, Any]:
    return {
        "id": "msg_test",
        "type": "message",
        "role": "assistant",
        "model": MODEL,
        "content": content,
        "stop_reason": stop_reason,
        "stop_sequence": None,
        "usage": {"input_tokens": 100, "output_tokens": 10},
    }


def tool_call(name: str, arguments: dict[str, Any]) -> dict[str, Any]:
    return message([{"type": "tool_use", "id": "toolu_test", "name": name, "input": arguments}], "tool_use")


def text(reply: str) -> dict[str, Any]:
    return message([{"type": "text", "text": reply}], "end_turn")


@dataclass
class ScriptedClaude:
    """A real Anthropic client whose transport replays the analyst's turns in order and approves every query."""

    turns: list[dict[str, Any]]
    analyst_calls: int = 0
    # The system prompt of each analyst call, in order.
    systems: list[str] = field(default_factory=list[str])
    reviewer_calls: int = 0

    def client(self) -> anthropic.AsyncAnthropic:
        transport = httpx2.MockTransport(self.answer)
        return anthropic.AsyncAnthropic(
            api_key="test", max_retries=0, http_client=httpx2.AsyncClient(transport=transport)
        )

    def answer(self, request: httpx2.Request) -> httpx2.Response:
        body = json.loads(request.content)
        if "format" in body.get("output_config", {}):
            self.reviewer_calls += 1
            return httpx2.Response(200, json=message([{"type": "text", "text": json.dumps(APPROVED)}], "end_turn"))
        self.analyst_calls += 1
        self.systems.append("".join(block["text"] for block in body["system"]))
        turn = self.turns[(self.analyst_calls - 1) % len(self.turns)]
        return httpx2.Response(200, json=turn)
