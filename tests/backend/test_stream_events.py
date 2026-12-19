import asyncio
from unittest.mock import patch

import httpx
import pytest
from fastapi.testclient import TestClient

from retrospeedlab.backend.main import app
from retrospeedlab.backend.streamelements import events, session

STREAM_KEY = {"X-API-Key": "stream-key"}
CHANNEL_PATH = "/kappa/v2/channels/me"
SESSION_PATH = "/kappa/v2/sessions/channel"


@pytest.mark.parametrize("fails_once", [True, False])
@pytest.mark.parametrize("failure", [httpx.ConnectTimeout, httpx.ConnectError])
def test_stream_events_retry_a_channel_connect_failure(failure: type[httpx.TransportError], fails_once: bool) -> None:
    paths: list[str] = []

    def upstream(request: httpx.Request) -> httpx.Response:
        path = request.url.path
        paths.append(path)
        if path == CHANNEL_PATH:
            if paths == [CHANNEL_PATH] or not fails_once:
                raise failure("channel connection failed", request=request)
            return httpx.Response(200, json={"_id": "channel"})
        assert path == SESSION_PATH
        return httpx.Response(
            200,
            json={
                "data": {
                    "follower-latest": {"name": "player"},
                    "subscriber-latest": {"name": ""},
                    "raid-latest": {"name": ""},
                    "cheer-latest": {"name": ""},
                    "follower-total": {"count": 38},
                    "subscriber-total": {"count": 0},
                }
            },
        )

    client = TestClient(app, raise_server_exceptions=fails_once)
    upstream_client = httpx.AsyncClient(transport=httpx.MockTransport(upstream))

    with patch.object(events.httpx, "AsyncClient", return_value=upstream_client):
        response = client.get("/live/stream-events", headers=STREAM_KEY)

    if fails_once:
        assert paths == [CHANNEL_PATH, CHANNEL_PATH, SESSION_PATH]
        assert response.status_code == 200
        assert response.json() == {
            "follower": "player",
            "subscriber": None,
            "raid": None,
            "cheer": None,
            "followers": 38,
            "subscribers": 0,
        }
    else:
        assert paths == [CHANNEL_PATH, CHANNEL_PATH]
        assert response.status_code == 500


def test_stream_events_answer_bad_gateway_when_streamelements_refuses_the_token() -> None:
    def upstream(request: httpx.Request) -> httpx.Response:
        return httpx.Response(401, json={"message": "Unauthorized"}, request=request)

    upstream_client = httpx.AsyncClient(transport=httpx.MockTransport(upstream))

    with patch.object(events.httpx, "AsyncClient", return_value=upstream_client):
        response = TestClient(app).get("/live/stream-events", headers=STREAM_KEY)

    assert response.status_code == 502


def test_stream_events_retry_a_server_error_from_streamelements() -> None:
    paths: list[str] = []

    def upstream(request: httpx.Request) -> httpx.Response:
        paths.append(request.url.path)
        if paths == [CHANNEL_PATH]:
            return httpx.Response(502, request=request)
        if request.url.path == CHANNEL_PATH:
            return httpx.Response(200, json={"_id": "channel"})
        return httpx.Response(200, json={"data": {"follower-latest": {"name": "player"}}}, request=request)

    upstream_client = httpx.AsyncClient(transport=httpx.MockTransport(upstream))

    data = asyncio.run(session.session_data(upstream_client))

    assert paths == [CHANNEL_PATH, CHANNEL_PATH, SESSION_PATH]
    assert data == {"follower-latest": {"name": "player"}}
