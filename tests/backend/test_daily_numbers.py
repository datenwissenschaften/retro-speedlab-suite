import os
import shutil
import subprocess
import sys
from datetime import date, timedelta
from pathlib import Path
from typing import Any

import pyarrow as pa
import pytest
from deltalake import write_deltalake
from fastapi.testclient import TestClient
from pytest_bdd import given, parsers, scenarios, then, when

from retrospeedlab.backend.config import LAKE_URL
from retrospeedlab.backend.database import utc_now
from retrospeedlab.backend.lakehouse import lake
from retrospeedlab.backend.lakehouse.lake import DAILY_NUMBERS
from retrospeedlab.backend.main import app
from retrospeedlab.console import CONSOLE_KEY
from retrospeedlab.daily_numbers import GROUPS

scenarios("features/daily_numbers.feature")

KEY = "console-key"
ROOT = Path(__file__).resolve().parents[2]
STARTUP = "import retrospeedlab.backend.config"
WEEK = 7
CALLERS = {
    "the owner's console": {"Authorization": f"Bearer {KEY}"},
    "someone with another key": {"Authorization": "Bearer guess"},
    "someone without a key": {},
}
FIELDS = ["change_percent", "direction", "good_when", "label", "rolling_7d", "unit", "yesterday"]
DAILY = pa.schema(
    [
        ("date", pa.date32()),
        ("metric", pa.string()),
        ("value", pa.float64()),
        ("computed_at", pa.timestamp("us", tz="UTC")),
    ]
)
KEYS = {metric.label: metric.key for metrics in GROUPS.values() for metric in metrics}


@pytest.fixture
def world() -> dict[str, Any]:
    shutil.rmtree(Path(LAKE_URL), ignore_errors=True)
    lake.served_rows.clear()
    return {"client": TestClient(app), "days": {}}


def days_ago(count: int) -> date:
    return utc_now().date() - timedelta(days=count)


def hold(world: dict[str, Any], label: str, values: dict[int, float]) -> None:
    world["days"].update({(KEYS[label], ago): value for ago, value in values.items()})
    world["number"] = label
    rows = [
        {"date": days_ago(ago), "metric": metric, "value": value, "computed_at": utc_now()}
        for (metric, ago), value in world["days"].items()
    ]
    write_deltalake(DAILY_NUMBERS.uri, pa.Table.from_pylist(rows, schema=DAILY), mode="overwrite")
    lake.served_rows.clear()


@given(parsers.parse('the lake holds "{label}" on these days'))
def holds_days(world: dict[str, Any], label: str, datatable: list[list[str]]) -> None:
    hold(world, label, {int(ago): float(value) for ago, value in datatable[1:]})


@given(parsers.parse('the lake holds "{label}" at {value:g} on each of the seven days before yesterday'))
def holds_week(world: dict[str, Any], label: str, value: float) -> None:
    hold(world, label, dict.fromkeys(range(2, WEEK + 2), value))


@given(parsers.parse('the lake holds "{label}" at {value:g} yesterday'))
def holds_yesterday(world: dict[str, Any], label: str, value: float) -> None:
    hold(world, label, {1: value})


@when(parsers.parse("{caller} asks for yesterday's numbers"))
def asks(world: dict[str, Any], caller: str) -> None:
    world["response"] = world["client"].get("/lakehouse/daily-numbers", headers=CALLERS[caller])


def number(world: dict[str, Any], label: str) -> dict[str, Any]:
    world["number"] = label
    response = world["response"]
    assert response.status_code == 200
    items = [item for group in response.json()["groups"] for item in group["items"]]
    [found] = [item for item in items if item["label"] == label]
    return found


def current(world: dict[str, Any]) -> dict[str, Any]:
    return number(world, world["number"])


@then(parsers.parse('"{label}" was {value:g} yesterday'))
def was(world: dict[str, Any], label: str, value: float) -> None:
    assert number(world, label)["yesterday"] == value


@then(parsers.parse('"{label}" has no value yesterday'))
def no_value(world: dict[str, Any], label: str) -> None:
    assert number(world, label)["yesterday"] is None


@then(parsers.parse("its 7-day average up to yesterday is {value:g}"))
def rolling(world: dict[str, Any], value: float) -> None:
    assert current(world)["rolling_7d"] == value


@then("it has no 7-day average")
def no_rolling(world: dict[str, Any]) -> None:
    assert current(world)["rolling_7d"] is None


@then(parsers.parse("it changed by {change:g} percent, {direction}"))
def changed(world: dict[str, Any], change: float, direction: str) -> None:
    found = current(world)
    assert (found["change_percent"], found["direction"]) == (change, direction)


@then("it changed by no percentage, up")
def changed_without_percentage(world: dict[str, Any]) -> None:
    found = current(world)
    assert (found["change_percent"], found["direction"]) == (None, "up")


@then("it changed by no percentage, in no direction")
def unchanged(world: dict[str, Any]) -> None:
    found = current(world)
    assert (found["change_percent"], found["direction"]) == (None, None)


@then(parsers.parse('"{label}" is good when it goes {way}'))
def good_when(world: dict[str, Any], label: str, way: str) -> None:
    assert number(world, label)["good_when"] == way


@then("the groups are Audience, Play, Website, The AI and Health")
def groups(world: dict[str, Any]) -> None:
    body = world["response"].json()
    assert [group["name"] for group in body["groups"]] == ["Audience", "Play", "Website", "The AI", "Health"]
    assert body["day"] == days_ago(1).isoformat()


@then(
    "every number holds its label, yesterday, its 7-day average, its change, its direction, its good way and its unit"
)
def fields(world: dict[str, Any]) -> None:
    items = [item for group in world["response"].json()["groups"] for item in group["items"]]
    assert len(items) == len(KEYS)
    assert all(sorted(item) == FIELDS for item in items)


@then(parsers.parse("the answer is {status:d}"))
def answer(world: dict[str, Any], status: int) -> None:
    assert world["response"].status_code == status


@when("the backend starts without CONSOLE_API_KEY", target_fixture="started")
def starts_without_key() -> subprocess.CompletedProcess[str]:
    environment = {name: value for name, value in os.environ.items() if name != CONSOLE_KEY}
    return subprocess.run([sys.executable, "-c", STARTUP], cwd=ROOT, env=environment, capture_output=True, text=True)


@then("it stops and names CONSOLE_API_KEY")
def stops(started: subprocess.CompletedProcess[str]) -> None:
    assert started.returncode != 0
    assert f"KeyError: '{CONSOLE_KEY}'" in started.stderr
