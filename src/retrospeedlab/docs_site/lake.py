from datetime import datetime

from retrospeedlab.docs_site.cells import Cell, Table, Tile, bar, number, pill, text
from retrospeedlab.docs_site.labels import (
    NOT_YET,
    age_label,
    bytes_label,
    compact_label,
    count_label,
    counted,
    duration_label,
    fixed,
    rounded,
    share_label,
)
from retrospeedlab.docs_site.payloads import LakeTable, Platform, SourceNumber, SourceStatus

DAG_PREFIX = "lakehouse_"
RAW_LAYER = "bronze"
SERVED_STORE = "lake"
SUCCESS = "success"
LAYERS = (
    (RAW_LAYER, "Bronze", "Raw events and API snapshots, exactly as they arrived"),
    ("silver", "Silver", "Cleaned games, runs, splits, lab runs, reports and highscores"),
    ("gold", "Gold", "The answers: records, costly levels, lab outcomes, the platform"),
)
SOURCE_NAMES = {
    "backend": "Backend",
    "bluesky": "Bluesky",
    "bugsink": "Bugsink",
    "discord": "Discord",
    "github": "GitHub",
    "itch": "itch.io",
    "streamelements": "StreamElements",
    "tempo": "Tempo",
    "twitch": "Twitch",
    "umami": "Umami",
    "uptime": "Uptime Kuma",
    "youtube": "YouTube",
}


def source_name(source: str) -> str:
    return SOURCE_NAMES[source] if source in SOURCE_NAMES else source


def number_label(item: SourceNumber) -> str:
    value = count_label(int(item.value)) if item.value.is_integer() else fixed(item.value, 1)
    return f"{value} {item.unit}".strip()


def in_layer(platform: Platform, layer: str) -> list[LakeTable]:
    return [table for table in platform.tables if table.layer == layer]


def total_rows(tables: list[LakeTable]) -> int:
    return sum(table.rows for table in tables)


def total_bytes(tables: list[LakeTable]) -> int:
    return sum(table.bytes for table in tables)


def lake_tile(platform: Platform) -> Tile:
    detail = f"{bytes_label(total_bytes(platform.tables))} in {len(platform.tables)} tables"
    return Tile("Lake rows", compact_label(total_rows(platform.tables)), detail)


def events_tile(platform: Platform) -> Tile:
    raw = {table.table for table in in_layer(platform, RAW_LAYER)}
    added = sum(
        max(0, change.rows_now - change.rows_before) for change in platform.since_yesterday if change.table in raw
    )
    return Tile("Events a day", count_label(added), "raw rows added since yesterday")


def batch_tile(platform: Platform) -> Tile:
    runs = platform.dag_runs
    if not runs:
        return Tile("Batch success", NOT_YET, "no Airflow run yet")
    succeeded = sum(run.status == SUCCESS for run in runs)
    return Tile("Batch success", share_label(succeeded / len(runs)), f"of the last {len(runs)} Airflow runs")


def layers_table(platform: Platform) -> Table:
    layers = [(title, holds, in_layer(platform, layer)) for layer, title, holds in LAYERS]
    largest = max(total_rows(tables) for _, _, tables in layers)
    raw = bytes_label(total_bytes(in_layer(platform, RAW_LAYER)))
    served = bytes_label(total_bytes([table for table in platform.tables if table.store == SERVED_STORE]))
    rows: list[list[Cell]] = [
        [
            title,
            holds,
            bar(count_label(total_rows(tables)), total_rows(tables), largest),
            bytes_label(total_bytes(tables)),
        ]
        for title, holds, tables in layers
    ]
    return Table(
        [text("Layer"), text("Holds"), number("Rows"), number("Size")],
        rows if platform.tables else [],
        "Storage totals appear after the first hourly measurement.",
        f"Cleaning turns {raw} of raw history into {served} that the website reads." if platform.tables else None,
        None,
    )


def stream_table(platform: Platform, now: datetime) -> Table:
    stream = platform.stream
    columns = [text("Measure"), number("Value")]
    empty = "The stream reports after its first minute of live events."
    if stream is None:
        return Table(columns, [], empty, None, None)
    rows: list[list[Cell]] = [
        ["Live-run events per minute", count_label(rounded(stream.events_per_minute))],
        ["Median lag", duration_label(stream.lag_seconds)],
        ["Longest lag", duration_label(stream.lag_max_seconds)],
        ["Last event", age_label(stream.last_event_at, now)],
    ]
    takeaway = f"A live-run event reaches the lake {duration_label(stream.lag_seconds)} after it happens."
    return Table(columns, rows, empty, takeaway, None)


def dag_runs_table(platform: Platform, now: datetime) -> Table:
    runs = platform.dag_runs
    longest = max((run.seconds for run in runs), default=0)
    succeeded = sum(run.status == SUCCESS for run in runs)
    rows: list[list[Cell]] = [
        [
            age_label(run.started_at, now),
            run.dag.replace(DAG_PREFIX, ""),
            count_label(run.jobs),
            bar(duration_label(run.seconds), run.seconds, longest),
            pill(run.status),
        ]
        for run in runs
    ]
    share = "All" if succeeded == len(runs) else str(succeeded)
    return Table(
        [text("Started"), text("Run"), number("Jobs"), number("Duration"), text("Status")],
        rows,
        "No batch run has finished yet.",
        f"{share} of the last {counted(len(runs), 'run')} succeeded." if runs else None,
        None,
    )


def source_numbers_table(platform: Platform) -> Table:
    rows: list[list[Cell]] = [
        [source_name(item.source), item.label, number_label(item), item.window] for item in platform.source_numbers
    ]
    columns = [text("Source"), text("Number"), number("Value"), text("Window")]
    return Table(columns, rows, "No source number has been loaded yet.", None, None)


def ingests_takeaway(feeds: list[SourceStatus], now: datetime) -> str | None:
    if not feeds:
        return None
    sources = counted(len({item.source for item in feeds}), "source")
    oldest = min(item.last_ingest_at for item in feeds)
    return f"{counted(len(feeds), 'feed')} from {sources}; the oldest load was {age_label(oldest, now)}."


def source_ingests_table(platform: Platform, now: datetime) -> Table:
    rows: list[list[Cell]] = [
        [
            source_name(item.source),
            item.stream,
            age_label(item.last_ingest_at, now),
            count_label(item.last_records),
            count_label(item.total_records),
        ]
        for item in platform.sources
    ]
    return Table(
        [text("Source"), text("Feed"), text("Last load"), number("Rows loaded"), number("Rows kept")],
        rows,
        "No external source has been loaded yet.",
        ingests_takeaway(platform.sources, now),
        None,
    )
