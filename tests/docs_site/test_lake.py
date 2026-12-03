from datetime import UTC, datetime

import msgspec

from retrospeedlab.docs_site.cells import Bar, Tile, pill
from retrospeedlab.docs_site.lake import (
    batch_tile,
    dag_runs_table,
    events_tile,
    lake_tile,
    layers_table,
    source_ingests_table,
    source_numbers_table,
    stream_table,
)
from retrospeedlab.docs_site.payloads import DagRun, LakeTable, Platform, SourceStatus

NOW = datetime(2026, 11, 15, 12, 0, tzinfo=UTC)
AT = "2026-11-15T11:48:00Z"


def table(name: str, layer: str, store: str, rows: int) -> dict[str, object]:
    return {"table": name, "layer": layer, "store": store, "rows": rows, "bytes": rows * 100}


def run(dag: str, seconds: int, status: str) -> dict[str, object]:
    return {"dag": dag, "started_at": AT, "seconds": seconds, "status": status, "jobs": 7}


PLATFORM = msgspec.convert(
    {
        "tables": [
            table("silver.reports", "silver", "lake", 4),
            table("bronze.events", "bronze", "home-lab", 100),
            table("silver.games", "silver", "lake", 9),
        ],
        "since_yesterday": [
            {"table": "bronze.events", "rows_before": 60, "rows_now": 100},
            {"table": "silver.games", "rows_before": 1, "rows_now": 9},
        ],
        "dag_runs": [run("lakehouse_hourly", 135, "success"), run("lakehouse_nightly", 270, "failed")],
        "stream": {"events_per_minute": 41.6, "lag_seconds": 2.04, "lag_max_seconds": 9.5, "last_event_at": AT},
        "sources": [
            {"source": "itch", "stream": "downloads", "last_ingest_at": AT, "last_records": 3, "total_records": 1200},
            {
                "source": "itch",
                "stream": "numbers",
                "last_ingest_at": "2026-11-15T07:00:00Z",
                "last_records": 1,
                "total_records": 9,
            },
        ],
        "source_numbers": [
            {
                "source": "twitch",
                "metric": "followers",
                "label": "Followers",
                "value": 1234,
                "unit": "",
                "window": "now",
            }
        ],
    },
    type=Platform,
    strict=False,
)
EMPTY = msgspec.structs.replace(
    PLATFORM, tables=list[LakeTable](), dag_runs=list[DagRun](), stream=None, sources=list[SourceStatus]()
)


def test_the_lake_tiles_total_the_lake_count_the_raw_events_of_the_last_day_and_score_the_batch_runs() -> None:
    assert lake_tile(PLATFORM) == Tile("Lake rows", "113", "11.0 KB in 3 tables")
    assert events_tile(PLATFORM).value == "40"
    assert batch_tile(PLATFORM) == Tile("Batch success", "50.0%", "of the last 2 Airflow runs")
    assert batch_tile(EMPTY).value == "—"


def test_the_layers_sum_rows_and_storage_with_a_bar_and_the_cleaning_in_one_sentence() -> None:
    layers = layers_table(PLATFORM)
    assert [[row[0], row[2], row[3]] for row in layers.rows] == [
        ["Bronze", Bar("100", 1), "9.8 KB"],
        ["Silver", Bar("13", 0.13), "1.3 KB"],
        ["Gold", Bar("0", 0), "0 B"],
    ]
    assert layers.takeaway == "Cleaning turns 9.8 KB of raw history into 1.3 KB that the website reads."
    assert (layers_table(EMPTY).rows, layers_table(EMPTY).takeaway) == ([], None)


def test_the_stream_shows_its_pulse_and_lag_in_one_sentence_or_waits_for_the_first_minute() -> None:
    stream = stream_table(PLATFORM, NOW)
    assert stream.rows == [
        ["Live-run events per minute", "42"],
        ["Median lag", "2.0 s"],
        ["Longest lag", "9.5 s"],
        ["Last event", "12 min ago"],
    ]
    assert stream.takeaway == "A live-run event reaches the lake 2.0 s after it happens."
    assert (stream_table(EMPTY, NOW).rows, stream_table(EMPTY, NOW).takeaway) == ([], None)


def test_the_batch_runs_show_a_duration_bar_and_a_status_pill() -> None:
    runs = dag_runs_table(PLATFORM, NOW)
    assert runs.rows[0] == ["12 min ago", "hourly", "7", Bar("2 min", 0.5), pill("success")]
    assert runs.takeaway == "1 of the last 2 runs succeeded."
    one = msgspec.structs.replace(PLATFORM, dag_runs=PLATFORM.dag_runs[:1])
    assert dag_runs_table(one, NOW).takeaway == "All of the last 1 run succeeded."


def test_the_sources_show_their_freshness() -> None:
    assert source_numbers_table(PLATFORM).rows == [["Twitch", "Followers", "1,234", "now"]]
    ingests = source_ingests_table(PLATFORM, NOW)
    assert ingests.rows[0] == ["itch.io", "downloads", "12 min ago", "3", "1,200"]
    assert ingests.takeaway == "2 feeds from 1 source; the oldest load was 5 h ago."
