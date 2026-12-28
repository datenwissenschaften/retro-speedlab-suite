import json
from datetime import UTC, datetime, timedelta

import httpx2
from altcha import create_challenge  # pyright: ignore[reportUnknownVariableType]
from fastapi.testclient import TestClient
from pytest_bdd import given, parsers, scenarios, then, when

from retrospeedlab.ask.proof import ALGORITHM, COST
from tests.ask.conftest import ALTCHA_KEY, RIVAL, Stream, solved

scenarios("features/oracle_door.feature")


def send(client: TestClient, question: str, solution: str) -> httpx2.Response:
    return client.post("/api/ask", json={"question": question, "altcha": solution, "style": RIVAL})


@given("the stream cannot be reached")
def stream_down(stream: Stream) -> None:
    stream.down = True


@when(parsers.parse('a visitor asks "{question}" without a proof of work'))
def without_proof(client: TestClient, replies: list[httpx2.Response], question: str) -> None:
    replies.append(client.post("/api/ask", json={"question": question, "style": RIVAL}))


@when(parsers.parse('a visitor asks "{question}" with a challenge signed by another key'))
def foreign_proof(client: TestClient, replies: list[httpx2.Response], question: str) -> None:
    replies.append(send(client, question, solved(create_challenge(ALGORITHM, COST, hmac_secret="someone else"))))


@when(parsers.parse('a visitor asks "{question}" with a solution older than its challenge allows'))
def expired_proof(client: TestClient, replies: list[httpx2.Response], question: str) -> None:
    expired = datetime.now(UTC) - timedelta(minutes=1)
    replies.append(
        send(client, question, solved(create_challenge(ALGORITHM, COST, expires_at=expired, hmac_secret=ALTCHA_KEY)))
    )


@when(parsers.parse('the same solution is sent again with "{question}"'))
def replayed(client: TestClient, replies: list[httpx2.Response], question: str) -> None:
    first = replies[-1].request
    solution = json.loads(first.content)["altcha"]
    replies.append(send(client, question, solution))


@then("the question is refused")
def refused(replies: list[httpx2.Response]) -> None:
    assert replies[-1].status_code == 422


@then(parsers.parse('the question is refused because "{reason}"'))
def refused_because(replies: list[httpx2.Response], reason: str) -> None:
    assert replies[-1].status_code == 403
    assert replies[-1].json()["detail"] == reason


@then(parsers.parse('the stream heard only "{question}" answered with "{answer}"'))
def stream_heard(stream: Stream, question: str, answer: str) -> None:
    assert stream.heard == [{"question": question, "answer": answer}]


@then("the stream heard nothing")
def stream_silent(stream: Stream) -> None:
    assert stream.heard == []


def preflight(client: TestClient, origin: str) -> httpx2.Response:
    headers = {
        "Origin": origin,
        "Access-Control-Request-Method": "POST",
        "Access-Control-Request-Headers": "content-type",
    }
    return client.options("/api/ask", headers=headers)


@then(parsers.parse('a question from "{origin}" is allowed'))
def origin_allowed(client: TestClient, origin: str) -> None:
    assert preflight(client, origin).headers["access-control-allow-origin"] == origin


@then(parsers.parse('a question from "{origin}" is not allowed'))
def origin_refused(client: TestClient, origin: str) -> None:
    assert "access-control-allow-origin" not in preflight(client, origin).headers
