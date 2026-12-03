import gzip
import json

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from retrospeedlab.backend.database import Base, engine
from retrospeedlab.backend.live.router import router

from .lake import stream_outbox
from .moments import IDLE, PRACTICE, speedrun_metadata
from .test_games import COLLECTION

KEY = {"X-API-Key": "upload-key"}

app = FastAPI()
app.include_router(router)
client = TestClient(app)


@pytest.fixture(autouse=True)
def tables() -> None:
    Base.metadata.create_all(engine)


def put_live(snapshot: dict) -> None:
    body = gzip.compress(json.dumps(snapshot).encode())
    assert client.put("/live/snapshot", content=body, headers=KEY).status_code == 204


def test_the_public_run_names_the_movie_and_the_level_it_shows() -> None:
    snapshot = {"metadata": speedrun_metadata(3, 74.76, None, IDLE)}
    assert (
        client.put("/live/snapshot", content=gzip.compress(json.dumps(snapshot).encode()), headers=KEY).status_code
        == 204
    )
    stream_outbox(COLLECTION)

    movie = client.get("/live/speedrun").json()["movie"]

    assert (movie["version"], movie["part"]) == ("abc123def456", "Level 2")
    assert movie["segments"][0]["reached"] == "Cave2"


def test_a_snapshot_with_a_broken_run_is_refused_and_the_served_one_kept() -> None:
    good = {"metadata": speedrun_metadata(3, 74.76, None, IDLE)}
    broken = {"metadata": {"speedrun": {"movie": None, "compare": None, "updated_at": "2026-10-31T21:55:37+00:00"}}}

    def upload(snapshot: dict, headers: dict[str, str]) -> int:
        body = gzip.compress(json.dumps(snapshot).encode())
        return client.put("/live/snapshot", content=body, headers=headers).status_code

    assert upload(good, {}) == 422
    assert upload(good, KEY) == 204
    assert upload(broken, KEY) == 422
    stream_outbox(COLLECTION)
    assert client.get("/live/speedrun").json()["movie"]["version"] == "abc123def456"


def test_the_run_of_a_collection_game_without_a_platform_is_shown() -> None:
    snapshot = {"metadata": speedrun_metadata(3, 74.76, None, IDLE)}
    assert "platform" not in snapshot["metadata"]["speedrun"]["game"]
    body = gzip.compress(json.dumps(snapshot).encode())

    assert client.put("/live/snapshot", content=body, headers=KEY).status_code == 204
    stream_outbox(COLLECTION)
    game = client.get("/live/speedrun").json()["game"]

    assert (game["title"], game["collection"], game["category"]) == ("Pixel Pilgrim", "RetroSpeedLab24", "Any%")


def test_the_live_speedrun_tells_how_far_every_practised_level_got() -> None:
    snapshot = {"metadata": speedrun_metadata(3, 74.76, None, IDLE)}
    assert (
        client.put("/live/snapshot", content=gzip.compress(json.dumps(snapshot).encode()), headers=KEY).status_code
        == 204
    )
    stream_outbox(COLLECTION)

    practice = client.get("/live/speedrun").json()["practice"]

    assert practice == {"Level 2": PRACTICE}
