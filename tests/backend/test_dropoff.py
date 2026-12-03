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
from retrospeedlab.backend.lakehouse import lake
from retrospeedlab.backend.lakehouse.lake import HUMAN_DROPOFF
from retrospeedlab.backend.main import app

from .test_games import COLLECTION, published

GAME = "comet_courier"
SINCE = datetime(2026, 11, 16, tzinfo=UTC)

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


def dropoff_level(level_index: int, reached: int, ended: int) -> dict[str, object]:
    return {
        "game": GAME,
        "level_index": level_index,
        "level": f"Stage {level_index + 1}",
        "reached": reached,
        "ended": ended,
        "ended_share": ended / reached,
        "human_median_frames": 900 + level_index,
        "ai_frames": 600 + level_index,
        "humans": 2,
        "runs": 24,
        "won": 4,
        "since": SINCE,
    }


def test_without_data_the_dropoff_is_empty() -> None:
    dropoff = client.get(f"/lakehouse/dropoff/{GAME}").json()
    assert dropoff == {"game": GAME, "runs": 0, "won": 0, "enough": False, "since": None, "levels": []}


def test_an_unknown_game_has_no_dropoff() -> None:
    assert client.get("/lakehouse/dropoff/no_such_game").status_code == 404


def test_the_dropoff_is_served_level_by_level_and_enough_from_twenty_runs() -> None:
    written(HUMAN_DROPOFF, [dropoff_level(1, 12, 8), dropoff_level(0, 24, 12)])
    dropoff = client.get(f"/lakehouse/dropoff/{GAME}").json()
    assert (dropoff["runs"], dropoff["won"], dropoff["enough"]) == (24, 4, True)
    assert [(level["level_index"], level["ended_share"]) for level in dropoff["levels"]] == [(0, 0.5), (1, 8 / 12)]
