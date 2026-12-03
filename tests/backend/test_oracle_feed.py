import httpx
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pytest_bdd import parsers, scenarios, then, when

from retrospeedlab.backend.oracle.feed import MAX_ANSWER_CHARS, SHOWN_ANSWERS, OracleFeed
from retrospeedlab.backend.oracle.router import oracle_router

scenarios("features/oracle_feed.feature")

KEY = "oracle-feed-key"
LONG_ANSWER = "<a very long answer>"


@pytest.fixture
def client() -> TestClient:
    app = FastAPI()
    app.include_router(oracle_router(OracleFeed(SHOWN_ANSWERS), KEY))
    return TestClient(app)


def tell(client: TestClient, key: str, question: str, answer: str) -> httpx.Response:
    spoken = {"question": question, "answer": "a" * (MAX_ANSWER_CHARS + 1) if answer == LONG_ANSWER else answer}
    return client.post("/live/oracle", json=spoken, headers={"X-API-Key": key})


@when(
    parsers.parse('Ask me anything tells that the Oracle answered "{question}" with "{answer}"'),
    target_fixture="told",
)
def ask_app_tells(client: TestClient, question: str, answer: str) -> httpx.Response:
    return tell(client, KEY, question, answer)


@when(
    parsers.parse('someone without the feed key tells that the Oracle answered "{question}" with "{answer}"'),
    target_fixture="told",
)
def stranger_tells(client: TestClient, question: str, answer: str) -> httpx.Response:
    return tell(client, "guess", question, answer)


def feed(client: TestClient) -> list[dict[str, str]]:
    response = client.get("/live/oracle")
    assert response.status_code == 200
    return response.json()["items"]


@then(parsers.parse('the stream\'s Oracle feed holds "{question}" answered with "{answer}"'))
def feed_holds(client: TestClient, question: str, answer: str) -> None:
    [item] = feed(client)
    assert (item["question"], item["answer"]) == (question, answer)


@then("the feed's entries hold only the time, the question and the answer")
def only_the_words(client: TestClient) -> None:
    assert {tuple(sorted(item)) for item in feed(client)} == {("answer", "at", "question")}


@then("they are turned away")
def turned_away(told: httpx.Response) -> None:
    assert told.status_code == 401


@then("the stream's Oracle feed is empty")
def feed_empty(client: TestClient, told: httpx.Response) -> None:
    assert told.status_code in (204, 401)
    assert feed(client) == []
