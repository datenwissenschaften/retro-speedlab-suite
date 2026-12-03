import json
from datetime import UTC, date, datetime, timedelta
from typing import Any

import httpx
import pytest
import respx
from pyspark.sql import SparkSession
from pyspark.sql import functions as F
from pytest_bdd import given, parsers, scenarios, then, when

from retrospeedlab.lake.daily.build import build_daily_numbers
from retrospeedlab.lake.daily.catalog import DAILY_NUMBERS
from retrospeedlab.lake.engagement.stream import TWITCH_MINUTES
from retrospeedlab.lake.engagement.umami import CELLS, UMAMI
from retrospeedlab.lake.lake.catalog import LAB_RUNS, RECORDS_DAILY, RUN_VERSIONS, SEARCH_EVENTS, SOURCES, Table
from retrospeedlab.lake.lake.tables import append_rows, read
from retrospeedlab.lake.quality.gate import batch_gate
from retrospeedlab.lake.settings import Settings
from retrospeedlab.lake.sources.bronze import RECORD
from retrospeedlab.lake.sources.catalog import TRACE_DAILY
from retrospeedlab.lake.sources.number import Number
from retrospeedlab.lake.sources.plays import ALL_TIME, ModePlays
from retrospeedlab.lake.sources.record import SourceRecord
from retrospeedlab.lake.sources.registry import DAILY, NUMBERS, PLAYS
from retrospeedlab.lake.sources.umami import MILLISECONDS, SiteDay, umami_days
from retrospeedlab.lake.stream.search_rows import CHAT_EVENTS

scenarios("features/daily_numbers.feature")

MOMENT = "%Y-%m-%d %H:%M"
GAME = "comet_courier"
CHANNEL = "retrospeedlab"
UMAMI_API = "https://umami.test/api"
DAY_MILLISECONDS = 24 * 3600 * MILLISECONDS
# the visitors Umami counts for the day that starts at each midnight
VISITORS = {"2026-12-03": 7, "2026-12-04": 2}
SCHEMAS: dict[Table, str] = {
    SEARCH_EVENTS: "topic string, key string, event_at timestamp, payload string, date date",
    RECORDS_DAILY: "game string, date date, best_seconds double, record_seconds double, saved_seconds double",
    RUN_VERSIONS: "event_id long, game string, received_at timestamp",
    LAB_RUNS: "game string, stamp string, started_at timestamp, outcome string, cost_usd double",
    TRACE_DAILY: "date date, observations long, tokens long, cost_usd double",
}
Rows = list[tuple[Any, ...]]


def moment(text: str) -> datetime:
    return datetime.strptime(text, MOMENT).replace(tzinfo=UTC)


def day(text: str) -> date:
    return date.fromisoformat(text)


def rows_of(datatable: list[list[str]]) -> list[dict[str, str]]:
    header, *rows = datatable
    return [dict(zip(header, row, strict=True)) for row in rows]


def append(spark: SparkSession, settings: Settings, table: Table, rows: Rows) -> None:
    append_rows(table, settings.lake, spark.createDataFrame(rows, SCHEMAS[table]))


def append_records(
    spark: SparkSession, settings: Settings, source: str, stream: str, records: list[tuple[datetime, SourceRecord]]
) -> None:
    rows = [(source, stream, record.key, json.dumps(record.body), at) for at, record in records]
    frame = spark.createDataFrame(rows, RECORD).withColumn("date", F.to_date("fetched_at"))
    append_rows(SOURCES, settings.lake, frame)


def append_events(spark: SparkSession, settings: Settings, topic: str, payloads: list[dict[str, Any]]) -> None:
    def event(payload: dict[str, Any]) -> tuple[Any, ...]:
        arrived = datetime.fromisoformat(payload["minute"]) + timedelta(minutes=1)
        return (topic, CHANNEL, arrived, json.dumps(payload), arrived.date())

    append(spark, settings, SEARCH_EVENTS, [event(payload) for payload in payloads])


@given("a lake that has collected nothing yet")
def empty_lake(spark: SparkSession, settings: Settings) -> None:
    for table in SCHEMAS:
        append(spark, settings, table, [])
    append_records(spark, settings, "none", "none", [])


@given("these Twitch minutes")
def twitch_minutes(spark: SparkSession, settings: Settings, datatable: list[list[str]]) -> None:
    payloads = [
        {
            "minute": moment(row["minute"]).isoformat(),
            "live": row["live"] == "true",
            "viewers": int(row["viewers"]),
            "followers": int(row["followers"]),
        }
        for row in rows_of(datatable)
    ]
    append_events(spark, settings, TWITCH_MINUTES, payloads)


@given("these chat minutes")
def chat_minutes(spark: SparkSession, settings: Settings, datatable: list[list[str]]) -> None:
    payloads = [
        {"minute": moment(row["minute"]).isoformat(), "messages": int(row["messages"]), "chatters": 1}
        for row in rows_of(datatable)
    ]
    append_events(spark, settings, CHAT_EVENTS, payloads)


@given("these source numbers")
def source_numbers(spark: SparkSession, settings: Settings, datatable: list[list[str]]) -> None:
    for row in rows_of(datatable):
        number = Number(row["metric"], row["metric"], float(row["value"]), "", "now")
        append_records(spark, settings, row["source"], NUMBERS, [(moment(row["fetched_at"]), number.record)])


@given("these all-time plays")
def all_time_plays(spark: SparkSession, settings: Settings, datatable: list[list[str]]) -> None:
    for row in rows_of(datatable):
        started = int(row["started"])
        # the shorter windows count far more, so a build that read them would show it
        plays = [
            ModePlays(row["mode"], ALL_TIME, {GAME: started}, {}),
            ModePlays(row["mode"], "last_day", {GAME: 99}, {}),
        ]
        records = [(moment(row["fetched_at"]), found.record) for found in plays]
        append_records(spark, settings, row["source"], PLAYS, records)


@given("these days of the website")
def website_days(spark: SparkSession, settings: Settings, datatable: list[list[str]]) -> None:
    records = [
        (moment(row["fetched_at"]), SiteDay(row["date"], int(row["visitors"])).record) for row in rows_of(datatable)
    ]
    append_records(spark, settings, UMAMI, DAILY, records)


@given("these call-to-action cells")
def cta_cells(spark: SparkSession, settings: Settings, datatable: list[list[str]]) -> None:
    bodies: dict[tuple[str, str], dict[str, int]] = {}
    for row in rows_of(datatable):
        cell = "|".join(part for part in (row["experiment"], row["variant"], row["goal"]) if part)
        hour = moment(row["hour"]).isoformat()
        bodies.setdefault((row["event"], hour), {})[cell] = int(row["total"])
    records = [
        (
            datetime.fromisoformat(hour) + timedelta(hours=1),
            SourceRecord(f"www/{event}/{hour}", {"site": "www", "event": event, "hour": hour, "cells": cells}),
        )
        for (event, hour), cells in bodies.items()
    ]
    append_records(spark, settings, UMAMI, CELLS, records)


@given(parsers.parse("the search reported on {first} and {second}"))
def search_reported(spark: SparkSession, settings: Settings, first: str, second: str) -> None:
    received = [(index, GAME, moment(f"{text} 12:00")) for index, text in enumerate((first, second))]
    append(spark, settings, RUN_VERSIONS, received)


@given(parsers.parse("records broken on {when} in {first} and {second}"))
def records_broken(spark: SparkSession, settings: Settings, when: str, first: str, second: str) -> None:
    append(spark, settings, RECORDS_DAILY, [(game, day(when), 60.0, 60.0, 1.5) for game in (first, second)])


@given(parsers.parse("Tempo watched the lab for {first_cost:g} USD on {first} and {second_cost:g} USD on {second}"))
def tempo_watched(
    spark: SparkSession, settings: Settings, first_cost: float, first: str, second_cost: float, second: str
) -> None:
    append(spark, settings, TRACE_DAILY, [(day(first), 1, 1, first_cost), (day(second), 1, 1, second_cost)])


@given("these lab runs")
def lab_runs(spark: SparkSession, settings: Settings, datatable: list[list[str]]) -> None:
    runs = [
        (GAME, f"run-{index}", moment(row["started_at"]), row["outcome"], 1.0)
        for index, row in enumerate(rows_of(datatable))
    ]
    append(spark, settings, LAB_RUNS, runs)


def day_stats(request: httpx.Request) -> httpx.Response:
    start, end = int(request.url.params["startAt"]), int(request.url.params["endAt"])
    assert end == start + DAY_MILLISECONDS - 1
    started = datetime.fromtimestamp(start / MILLISECONDS, UTC)
    assert started == moment(f"{started.date().isoformat()} 00:00")
    return httpx.Response(200, json={"visitors": VISITORS[started.date().isoformat()], "pageviews": 1})


@when(parsers.parse("the sources load the website's days at {at}"), target_fixture="loaded")
def load_days(settings: Settings, at: str) -> list[SiteDay]:
    with respx.mock:
        respx.post(f"{UMAMI_API}/auth/login").respond(json={"token": "token"})
        respx.get(f"{UMAMI_API}/websites/{settings.sources.umami.website}/stats").mock(side_effect=day_stats)
        return umami_days(settings.sources.umami, moment(at))


@then(
    parsers.parse(
        "they hold {first:d} visitors on {first_day} and {second:d} on {second_day}, "
        "each counted from midnight to midnight UTC"
    )
)
def loaded_days(loaded: list[SiteDay], first: int, first_day: str, second: int, second_day: str) -> None:
    assert sorted(loaded, key=lambda found: found.date) == [SiteDay(first_day, first), SiteDay(second_day, second)]


@when(parsers.parse("the gold job builds the daily numbers on {today}"), target_fixture="numbers")
def build(spark: SparkSession, settings: Settings, today: str) -> dict[tuple[date, str], float]:
    build_daily_numbers(spark, settings.lake, batch_gate("daily"), moment(f"{today} 08:00"))
    return {(row["date"], row["metric"]): row["value"] for row in read(spark, DAILY_NUMBERS, settings.lake).collect()}


@then(parsers.parse("the daily numbers of {when} are"))
def numbers_of(numbers: dict[tuple[date, str], float], when: str, datatable: list[list[str]]) -> None:
    found = {metric: value for (at, metric), value in numbers.items() if at == day(when)}
    expected = {row["metric"]: float(row["value"]) for row in rows_of(datatable)}
    assert found == pytest.approx(expected)


@then(parsers.parse("{when} has no daily numbers"))
def no_numbers(numbers: dict[tuple[date, str], float], when: str) -> None:
    assert [metric for (at, metric) in numbers if at == day(when)] == []


@then(parsers.parse("the daily numbers cover {first} and {last}"))
def cover(numbers: dict[tuple[date, str], float], first: str, last: str) -> None:
    assert sorted({at for at, _ in numbers}) == [day(first), day(last)]
