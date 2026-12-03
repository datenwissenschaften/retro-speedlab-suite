import base64
import shutil
from collections.abc import Iterator
from datetime import UTC, datetime
from pathlib import Path

import pyarrow as pa
import pytest
import respx
from deltalake import write_deltalake
from fastapi.testclient import TestClient

from retrospeedlab.backend.config import LAKE_URL
from retrospeedlab.backend.highscores.model import Highscore
from retrospeedlab.backend.lakehouse import lake
from retrospeedlab.backend.lakehouse.lake import LEVEL_SEGMENTS, MINING_SUMMARY, VERIFICATION_STATS
from retrospeedlab.backend.lakehouse.payloads import highscore_payload
from retrospeedlab.backend.main import app

from .test_games import COLLECTION, published

GAME = "comet_courier"
MINED_AT = datetime(2026, 11, 15, 12, tzinfo=UTC)

client = TestClient(app)


@pytest.fixture(autouse=True)
def empty_lake() -> Iterator[None]:
    shutil.rmtree(Path(LAKE_URL), ignore_errors=True)
    lake.served_rows.clear()
    published(COLLECTION)
    with respx.mock(assert_all_called=False):
        yield


def written(table: lake.LakeTable, rows: list[dict[str, object]]) -> None:
    write_deltalake(table.uri, pa.Table.from_pylist(rows), mode="overwrite")


def test_a_game_without_mined_data_says_so() -> None:
    mined = client.get(f"/lakehouse/mining/{GAME}").json()
    assert mined == {"game": GAME, "record": None, "segments": [], "history": [], "positions": [], "ram": []}
    humans = client.get(f"/lakehouse/humans/{GAME}").json()
    assert humans == {"game": GAME, "board_history": [], "humans": [], "splits": [], "verification": []}
    assert client.get("/lakehouse/verification").json() == []


def test_an_unknown_game_has_no_mined_data() -> None:
    assert client.get("/lakehouse/mining/no_such_game").status_code == 404


def test_the_mined_record_and_its_pieces_are_served() -> None:
    written(
        MINING_SUMMARY,
        [
            {
                "game": GAME,
                "record": "abc",
                "version": "1.2.0",
                "cartridge_version": "1.2.0",
                "labels": ["Stage", "X"],
                "frames": 8173,
                "pieces": 2,
                "identical_pieces": 2,
                "replays_identically": True,
                "costliest_level": "Stage 1",
                "costliest_frames": 8171,
                "costliest_share": 0.99,
                "costliest_piece_segment": 1,
                "costliest_piece_level": "Stage 1",
                "costliest_piece_frames": 8171,
                "mined_at": MINED_AT,
            }
        ],
    )
    piece = {"level": "Stage 1", "won": False, "identical": True, "game": GAME}
    written(
        LEVEL_SEGMENTS,
        [
            {
                **piece,
                "segment": 1,
                "entered": "RooftopRun",
                "reached": "Ironmaw",
                "first_frame": 2,
                "frames": 8171,
                "share": 0.99,
            },
            {
                **piece,
                "segment": 0,
                "entered": "Menu",
                "reached": "RooftopRun",
                "first_frame": 0,
                "frames": 2,
                "share": 0.01,
            },
        ],
    )
    mined = client.get(f"/lakehouse/mining/{GAME}").json()
    assert mined["record"]["replays_identically"] is True
    assert [segment["segment"] for segment in mined["segments"]] == [0, 1]


def test_verification_counts_are_served_for_the_homepage() -> None:
    written(
        VERIFICATION_STATS,
        [
            {
                "game": GAME,
                "side": "ai",
                "replays": 1,
                "verified": 1,
                "rejected": 0,
                "unserved": 0,
                "no_inputs": 0,
                "last_replayed_at": MINED_AT,
            }
        ],
    )
    [stats] = client.get("/lakehouse/verification").json()
    assert stats["verified"] == 1 and stats["side"] == "ai"


def test_a_highscore_event_carries_its_inputs_for_the_replays() -> None:
    highscore = Highscore(
        id=3, game=GAME, version="1.2.0", discord_id="1", name="Ada", frames=2, inputs=b"\x01\x02", set_at=MINED_AT
    )
    assert base64.b64decode(highscore_payload(highscore)["inputs"]) == b"\x01\x02"
