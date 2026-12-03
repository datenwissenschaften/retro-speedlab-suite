import asyncio
import json
from dataclasses import dataclass, field
from typing import Any

import httpx
import pytest
import respx
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pytest_bdd import given, parsers, scenarios, then, when

from retrospeedlab.addresses import ASK_URL
from retrospeedlab.backend.ask import command
from retrospeedlab.backend.discord.post import DISCORD_API
from retrospeedlab.backend.promotion.router import interactions_router
from tests.backend.test_promotion import SETTINGS, SIGNER

scenarios("features/discord_ask.feature")

ASK_KEY = "ask-key"
APPLICATION = "app-1"
TOKEN = "interaction-token"


@dataclass
class AskApp:
    answer: str | None
    questions: list[tuple[str, str, str]] = field(default_factory=list)
    replies: list[tuple[str, str, str]] = field(default_factory=list)


@pytest.fixture
def key() -> str | None:
    return ASK_KEY


@pytest.fixture
def ask_app(monkeypatch: pytest.MonkeyPatch) -> AskApp:
    app = AskApp(answer=None)

    async def asked(key: str, question: str, user: str) -> str:
        app.questions.append((key, question, user))
        if app.answer is None:
            raise httpx.ConnectError("The ask app is down")
        return app.answer

    async def edit_reply(application: str, token: str, text: str) -> None:
        app.replies.append((application, token, text))

    monkeypatch.setattr(command, "asked", asked)
    monkeypatch.setattr(command, "edit_reply", edit_reply)
    return app


@given(parsers.parse('the ask app answers "{answer}"'))
def answers(ask_app: AskApp, answer: str) -> None:
    ask_app.answer = answer


@given(parsers.parse("the ask app answers with {length:d} characters"))
def answers_long(ask_app: AskApp, length: int) -> None:
    ask_app.answer = "a" * length


@given("the ask app is down")
def down(ask_app: AskApp) -> None:
    ask_app.answer = None


@given("the backend has no key for the ask app", target_fixture="key")
def no_key() -> None:
    return None


@when(parsers.parse('the Discord user "{user}" asks "{question}" with /ask'), target_fixture="response")
def slash_ask(ask_app: AskApp, key: str | None, user: str, question: str) -> httpx.Response:
    app = FastAPI()
    app.include_router(interactions_router(SETTINGS, key))
    interaction = {
        "type": command.APPLICATION_COMMAND,
        "application_id": APPLICATION,
        "token": TOKEN,
        "member": {"user": {"id": user}},
        "data": {"name": command.NAME, "options": [{"name": command.QUESTION, "type": 3, "value": question}]},
    }
    body, timestamp = json.dumps(interaction).encode(), "1"
    signature = SIGNER.sign(timestamp.encode() + body).signature.hex()
    headers = {"X-Signature-Ed25519": signature, "X-Signature-Timestamp": timestamp}
    return TestClient(app).post("/promotion/interactions", content=body, headers=headers)


@then("Discord is told the bot is thinking")
def thinking(response: httpx.Response) -> None:
    assert response.status_code == 200
    assert response.json() == {"type": command.DEFERRED_REPLY}


@then(parsers.parse('the ask app was asked "{question}" for the Discord user "{user}"'))
def passed_on(ask_app: AskApp, question: str, user: str) -> None:
    assert ask_app.questions == [(ASK_KEY, question, user)]


@then(parsers.parse('the reply becomes "{text}" with a link to ask more'))
def reply_becomes(ask_app: AskApp, text: str) -> None:
    [(application, token, reply)] = ask_app.replies
    assert (application, token) == (APPLICATION, TOKEN)
    assert reply == f"{text}\n-# Ask more at <{ASK_URL}>"


@then(parsers.parse("the reply has at most {limit:d} characters"))
def fits(ask_app: AskApp, limit: int) -> None:
    [(_, _, reply)] = ask_app.replies
    assert len(reply) <= limit
    assert reply.endswith(f"<{ASK_URL}>")


@when("the backend offers /ask to Discord", target_fixture="offered")
def offers() -> dict[str, object]:
    with respx.mock(assert_all_called=True) as discord:
        discord.get(f"{DISCORD_API}/applications/@me").respond(json={"id": APPLICATION})
        created = discord.post(f"{DISCORD_API}/applications/{APPLICATION}/commands").respond(json={"id": "cmd"})
        asyncio.run(command.register("bot-token"))
    return json.loads(created.calls.last.request.content)


@then("Discord knows the command /ask with a required question")
def known(offered: dict[str, Any]) -> None:
    assert offered["name"] == "ask"
    assert [(option["name"], option["required"]) for option in offered["options"]] == [("question", True)]


@then("Discord is told the command is unknown")
def unknown(response: httpx.Response, ask_app: AskApp) -> None:
    assert response.status_code == 400
    assert ask_app.questions == []
