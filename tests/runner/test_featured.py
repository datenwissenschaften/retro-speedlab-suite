import httpx
import pytest

from retrospeedlab.runner.featured import featured_game

GAMES = ["b", "c", "d"]
BACKEND = "https://backend.test"


def client(handler: httpx.MockTransport) -> httpx.Client:
    return httpx.Client(base_url=BACKEND, transport=handler)


def answering(answer: dict[str, str]) -> httpx.MockTransport:
    def handle(request: httpx.Request) -> httpx.Response:
        assert request.url.path == "/engagement/featured"
        assert request.url.params.get_list("games") == GAMES
        return httpx.Response(200, json=answer)

    return httpx.MockTransport(handle)


def failing(request: httpx.Request) -> httpx.Response:
    raise httpx.ConnectTimeout("timed out", request=request)


@pytest.mark.parametrize(
    "transport",
    [
        answering({"mode": "fixed", "reason": "switched off", "featured": "b"}),
        answering({"mode": "adaptive", "reason": "learned order", "featured": "z"}),
        answering({"mode": "sideways", "reason": "unknown", "featured": "c"}),
        httpx.MockTransport(lambda request: httpx.Response(404, request=request)),
        httpx.MockTransport(failing),
    ],
)
def test_fixed_unknown_or_unavailable_answers_feature_the_first_game(transport: httpx.MockTransport) -> None:
    assert featured_game(client(transport), GAMES) == "b"


@pytest.mark.parametrize("mode", ["adaptive", "holdout"])
def test_an_adaptive_or_holdout_answer_features_the_named_game(mode: str) -> None:
    transport = answering({"mode": mode, "reason": "learned order", "featured": "d"})
    assert featured_game(client(transport), GAMES) == "d"
