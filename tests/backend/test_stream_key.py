from urllib.parse import parse_qs, urlparse

from fastapi import FastAPI
from fastapi.testclient import TestClient
from loguru import logger

from retrospeedlab.backend.main import app
from retrospeedlab.backend.oauth.client import OAuthClient
from retrospeedlab.backend.oauth.router import oauth_router
from retrospeedlab.backend.oauth.session import OAuthSession

STREAM_ORIGIN = "https://stream.retrospeedlab.com"
STREAM_KEY = {"X-API-Key": "stream-key"}
WRONG_KEY = {"X-API-Key": "wrong"}

client = TestClient(app)


def test_the_stream_sends_its_key_in_a_header() -> None:
    assert client.get("/live/stream-events", headers=WRONG_KEY).status_code == 401
    assert client.get("/live/snapshot", headers=STREAM_KEY).status_code in (200, 404)


def test_the_stream_key_is_no_longer_read_from_the_query() -> None:
    assert client.get("/live/snapshot", params={"api_key": "stream-key"}).status_code == 422


def test_the_stream_may_send_its_key_header_across_origins() -> None:
    for method in ("GET", "POST"):
        response = client.options(
            "/live/snapshot",
            headers={
                "Origin": STREAM_ORIGIN,
                "Access-Control-Request-Method": method,
                "Access-Control-Request-Headers": "x-api-key",
            },
        )

        assert response.status_code == 200
        assert response.headers["access-control-allow-origin"] == STREAM_ORIGIN
        assert "x-api-key" in response.headers["access-control-allow-headers"].lower()


def test_the_access_log_names_the_path_without_its_query() -> None:
    lines: list[str] = []
    sink = logger.add(lambda message: lines.append(message.record["message"]), level="INFO")

    client.get("/live/snapshot", params={"api_key": "secret", "v": "abc"}, headers=WRONG_KEY)
    logger.remove(sink)

    assert lines == ['testclient "GET /live/snapshot" 401']


def connect_app() -> TestClient:
    async def granted(form: dict[str, str]) -> dict:
        return {"refresh_token": "refresh", "access_token": "access", "expires_in": 3600}

    oauth = OAuthClient("restream", "id", "https://api.test/restream/callback", authorize_link, granted)
    connecting = FastAPI()
    connecting.include_router(oauth_router(OAuthSession(oauth)))
    return TestClient(connecting)


def authorize_link(state: str) -> str:
    return f"https://auth.example.com/authorize?state={state}"


def test_connecting_a_provider_takes_the_stream_key_only_in_its_header() -> None:
    connecting = connect_app()

    assert connecting.get("/restream/connect", params={"api_key": "stream-key"}).status_code == 405
    assert connecting.post("/restream/connect", params={"api_key": "stream-key"}).status_code == 422
    assert connecting.post("/restream/connect", headers=WRONG_KEY).status_code == 401
    authorize_url = connecting.post("/restream/connect", headers=STREAM_KEY).json()["authorize_url"]
    assert "stream-key" not in authorize_url


def test_the_state_a_connect_hands_out_is_spent_by_its_first_callback() -> None:
    connecting = connect_app()
    authorize_url = connecting.post("/restream/connect", headers=STREAM_KEY).json()["authorize_url"]
    callback = {"code": "code", "state": parse_qs(urlparse(authorize_url).query)["state"][0]}

    assert connecting.get("/restream/callback", params=callback).json() == {"connected": True}
    assert connecting.get("/restream/callback", params=callback).status_code == 400


def test_every_response_carries_the_security_headers_and_the_docs_are_not_served() -> None:
    health = client.get("/health")

    assert health.status_code == 200
    assert health.headers["x-content-type-options"] == "nosniff"
    assert health.headers["referrer-policy"] == "strict-origin-when-cross-origin"
    assert health.headers["x-frame-options"] == "DENY"
    assert health.headers["content-security-policy"] == "default-src 'none'; frame-ancestors 'none'"
    assert [client.get(path).status_code for path in ("/docs", "/redoc", "/openapi.json", "/")] == [404] * 4
