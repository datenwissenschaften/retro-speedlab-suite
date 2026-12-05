from datetime import UTC, date, datetime, time, timedelta

import pytest
from pyspark.sql import SparkSession
from pytest_bdd import given, parsers, scenarios, then, when

from retrospeedlab.lake.batch.maintenance import BUDGET, least_recently_maintained_first, maintain, record_maintained
from retrospeedlab.lake.batch.platform import TABLE_STATS, build_platform
from retrospeedlab.lake.lake.catalog import CORE_TABLES, PLATFORM_MAINTENANCE, PLATFORM_TABLES, Table
from retrospeedlab.lake.lake.tables import exists, read
from retrospeedlab.lake.lake.write import replace_counted
from retrospeedlab.lake.quality.gate import batch_gate
from retrospeedlab.lake.settings import Settings
from tests.lake.test_pipeline import START, events, stream_events

scenarios("features/maintenance_order.feature")

NAMED = {table.full_name: table for table in CORE_TABLES}
NIGHT = time(4, 20)
GATE = "platform"


def night(day: date) -> datetime:
    return datetime.combine(day, NIGHT, UTC)


def as_date(text: str) -> date:
    return date.fromisoformat(text)


@pytest.fixture
def measured() -> list[tuple[object, ...]]:
    return []


@given(parsers.parse("the platform measured {name} with {count:d} files"))
def measures(measured: list[tuple[object, ...]], name: str, count: int) -> None:
    table = NAMED[name]
    measured.append((name, str(table.layer), "lake", count, count, count, 1, START, START))


@given(parsers.parse("{name} was maintained on {day}"))
def was_maintained(spark: SparkSession, settings: Settings, name: str, day: str) -> None:
    record_maintained(spark, settings.lake, batch_gate(GATE), [NAMED[name]], night(as_date(day)))


@given("the stream has written its first events")
def first_events(spark: SparkSession, settings: Settings) -> None:
    stream_events(spark, settings, events())
    build_platform(spark, CORE_TABLES, settings.lake, batch_gate(GATE), START)


@when("the nightly maintenance orders the tables", target_fixture="order")
def orders(spark: SparkSession, settings: Settings, measured: list[tuple[object, ...]]) -> list[Table]:
    stats = spark.createDataFrame(measured, TABLE_STATS)
    replace_counted(PLATFORM_TABLES, settings.lake, stats, batch_gate(GATE))
    return least_recently_maintained_first(spark, CORE_TABLES, settings.lake)


@when(parsers.parse("the nightly maintenance runs on {day} with its budget"))
def runs(spark: SparkSession, settings: Settings, day: str) -> None:
    maintain(spark, CORE_TABLES, settings.lake, batch_gate(GATE), night(as_date(day)), BUDGET)


@when(parsers.parse("the nightly maintenance runs on {day} with no time"))
def runs_out(spark: SparkSession, settings: Settings, day: str) -> None:
    maintain(spark, CORE_TABLES, settings.lake, batch_gate(GATE), night(as_date(day)), timedelta(0))


@then(parsers.parse("it maintains {names} in that order"))
def in_order(order: list[Table], names: str) -> None:
    assert [table.full_name for table in order] == names.split(", ")


@then(parsers.parse("{name} was last maintained on {day}"))
def last_maintained(spark: SparkSession, settings: Settings, name: str, day: str) -> None:
    recorded = {
        row["table"]: row["maintained_at"] for row in read(spark, PLATFORM_MAINTENANCE, settings.lake).collect()
    }
    assert recorded[name].date() == as_date(day)


@then("no table was maintained")
def none_maintained(spark: SparkSession, settings: Settings) -> None:
    assert not exists(spark, PLATFORM_MAINTENANCE, settings.lake)
