from datetime import UTC, date, datetime
from pathlib import Path
from typing import Any

import duckdb
from agentic_data_analyst import connect
from agentic_data_analyst.docs import search_docs
from pyarrow import fs
from pyspark.sql import SparkSession
from pytest_bdd import given, parsers, scenarios, then, when

from retrospeedlab.lake.ask.job import export_snapshot
from retrospeedlab.lake.lake.catalog import GAME_SUMMARY, GAMES, HIGHSCORES, RECORDS_DAILY, Table
from retrospeedlab.lake.settings import LakeSettings
from retrospeedlab.lake.sources.catalog import SOURCE_NUMBERS

from .conftest import lake_settings

scenarios("features/ask_export.feature")

AT = datetime(2026, 12, 2, 3, 30, tzinfo=UTC)
# The analyst's tables; the docs index lives in schemas of its own.
DATA = "schema_name = 'main'"
GAME = "comet_courier"
ROWS: dict[Table, list[dict[str, Any]]] = {
    GAMES: [
        {
            "number": 1,
            "slug": GAME,
            "title": "Pip Express",
            "version": "2.0.5",
            "genre": "Momentum platformer",
            "pitch": "Pip runs parcels over the rooftops.",
            "fetched_at": AT,
        }
    ],
    GAME_SUMMARY: [
        {
            "game": GAME,
            "title": "Pip Express",
            "won": True,
            "run_seconds": 301.5,
            "record_seconds": 301.5,
            "frames": 18090,
            "levels": 8,
            "levels_cleared": 8,
            "costliest_level": "Furnace",
            "costliest_frames": 4000,
            "costliest_share": 0.22,
            "hours_searched": 410.0,
            "lab_runs": 6,
            "lab_deployed": 2,
            "lab_minutes": 300.0,
            "saved_since_yesterday_seconds": 1.5,
            "run_updated_at": AT,
            "computed_at": AT,
        }
    ],
    RECORDS_DAILY: [
        {"game": GAME, "date": date(2026, 12, 1), "best_seconds": 303.0, "record_seconds": 303.0, "saved_seconds": 0.0}
    ],
    HIGHSCORES: [
        {"id": 7, "game": GAME, "version": "2.0.5", "name": "Ada", "frames": 21000, "set_at": AT, "event_id": 70}
    ],
    SOURCE_NUMBERS: [
        {
            "source": source,
            "metric": "followers",
            "label": "Followers",
            "value": 120.0,
            "unit": "",
            "window": "all time",
            "measured_at": AT,
            "computed_at": AT,
        }
        for source in ("twitch", "youtube", "bugsink", "discord")
    ],
}


@given(
    "the lake holds games, runs, records, highscores with player names and numbers of several sources",
    target_fixture="lake",
)
def lake_with_rows(spark: SparkSession, tmp_path: Path) -> LakeSettings:
    lake = lake_settings(tmp_path)
    for table, rows in ROWS.items():
        spark.createDataFrame(rows).write.format("delta").save(table.location(lake))
    return lake


@when("the snapshot is exported", target_fixture="snapshot")
def exported(spark: SparkSession, lake: LakeSettings, tmp_path: Path) -> Path:
    bucket = tmp_path / "retro-speedlab-ask"
    bucket.mkdir()
    target = bucket / "retrospeedlab.duckdb"
    export_snapshot(spark, lake, fs.LocalFileSystem(), str(target))
    return target


def _rows(snapshot: Path, sql: str) -> list[tuple[Any, ...]]:
    with duckdb.connect(str(snapshot), read_only=True) as connection:
        return connection.execute(sql).fetchall()


@then(parsers.parse('the snapshot has the tables "{names}"'))
def snapshot_tables(snapshot: Path, names: str) -> None:
    tables = _rows(snapshot, f"SELECT table_name FROM duckdb_tables() WHERE {DATA} ORDER BY table_name")
    assert [name for (name,) in tables] == names.split(", ")


@then("every table and column of the snapshot is described")
def described(snapshot: Path) -> None:
    assert _rows(snapshot, f"SELECT table_name FROM duckdb_tables() WHERE {DATA} AND comment IS NULL") == []
    assert (
        _rows(
            snapshot,
            f"SELECT table_name, column_name FROM duckdb_columns() WHERE NOT internal AND {DATA} AND comment IS NULL",
        )
        == []
    )


@then(parsers.parse('the docs search finds the page "{title}" at "{url}"'))
def docs_found(snapshot: Path, title: str, url: str) -> None:
    con = connect(snapshot)
    assert (title, url) in {(passage.title, passage.url) for passage in search_docs(con, "Delta tables Spark lake")}


@then("the highscores have no player names")
def no_names(snapshot: Path) -> None:
    columns = _rows(snapshot, "SELECT column_name FROM duckdb_columns() WHERE table_name = 'highscores'")
    assert [name for (name,) in columns] == ["game", "version", "frames", "set_at"]


@then("the streams hold only Twitch and YouTube numbers")
def only_streams(snapshot: Path) -> None:
    assert _rows(snapshot, "SELECT source, time_window FROM streams ORDER BY source") == [
        ("twitch", "all time"),
        ("youtube", "all time"),
    ]
