import gzip
import json

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from retrospeedlab.backend.database import Base, engine
from retrospeedlab.backend.live import router as router_module
from retrospeedlab.backend.live.knowledge import read_learned
from retrospeedlab.backend.live.router import router
from retrospeedlab.backend.live.store import SNAPSHOT

from .moments import IDLE, speedrun_metadata

KEY = {"X-API-Key": "upload-key"}
KNOWLEDGE = {
    "mechanics": [{"title": "Dash", "text": "A dash crosses gaps"}],
    "player": {"name": "Pilgrim", "text": "The hero", "sprite": "Pilgrim"},
    "enemies": [{"name": "Bigfoot", "text": "Stomps the ground", "sprite": "c3d4", "levels": ["Level 1", 2]}],
    "powerups": [{"name": "Clock", "text": "A ticking clock", "sprite": None, "effect": "More time"}],
    "levels": [{"name": "Level 1", "goal": "Ring the bell", "route": "Up the stairs", "hazards": ["Water"]}],
    "ram": [{"address": 170, "name": "level", "meaning": "The level number", "verified": True}],
}
SPRITES = [{"signature": "Pilgrim", "name": "Pilgrim", "png": "iVBORw0KGgo="}]

app = FastAPI()
app.include_router(router)
client = TestClient(app)


@pytest.fixture(autouse=True)
def tables() -> None:
    Base.metadata.create_all(engine)


def upload(speedrun: dict) -> int:
    body = gzip.compress(json.dumps({"metadata": {"speedrun": speedrun}}).encode())
    return client.put("/live/snapshot", content=body, headers=KEY).status_code


def learning_run() -> dict:
    speedrun = speedrun_metadata(3, 74.76, None, IDLE)["speedrun"]
    return {**speedrun, "knowledge": KNOWLEDGE, "sprites": SPRITES}


def test_a_run_without_knowledge_has_learned_nothing_yet() -> None:
    learned = read_learned(speedrun_metadata(3, 74.76, None, IDLE)["speedrun"])

    assert learned.knowledge.player is None
    assert learned.knowledge.enemies == [] and learned.knowledge.ram == [] and learned.knowledge.mechanics == []
    assert learned.sprites == []


def test_the_knowledge_serves_what_the_lab_wrote_down() -> None:
    assert upload(learning_run()) == 204

    learned = client.get("/live/knowledge").json()

    assert learned["knowledge"] == KNOWLEDGE
    assert learned["sprites"] == SPRITES


def test_the_knowledge_is_empty_until_the_core_writes_it() -> None:
    router_module.store.save_document(
        SNAPSHOT, gzip.compress(json.dumps({"metadata": speedrun_metadata(3, 74.76, None, IDLE)}).encode())
    )

    learned = client.get("/live/knowledge").json()

    assert learned == {
        "knowledge": {"mechanics": [], "player": None, "enemies": [], "powerups": [], "levels": [], "ram": []},
        "sprites": [],
    }


def test_a_snapshot_with_broken_knowledge_is_refused() -> None:
    assert upload(learning_run()) == 204

    assert upload({**learning_run(), "sprites": [{"signature": "Pilgrim", "name": "Pilgrim"}]}) == 422
    assert client.get("/live/knowledge").json()["sprites"] == SPRITES
