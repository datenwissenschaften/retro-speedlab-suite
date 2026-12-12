import shutil
from collections import Counter
from collections.abc import Iterator
from datetime import UTC, datetime, timedelta
from pathlib import Path

import httpx
import pyarrow as pa
import pytest
from deltalake import write_deltalake
from fastapi.testclient import TestClient
from pytest_bdd import given, parsers, scenarios, then, when

from retrospeedlab.backend.config import LAKE_URL
from retrospeedlab.backend.engagement.assignment import period_of
from retrospeedlab.backend.engagement.next_variant import NextVariant, next_variant
from retrospeedlab.backend.engagement.settings import ENGAGEMENT
from retrospeedlab.backend.lakehouse import lake
from retrospeedlab.backend.lakehouse.lake import VARIANT_SCORES
from retrospeedlab.backend.main import app

scenarios("features/next_variant.feature")

NOW = datetime(2026, 12, 12, 20, 0, tzinfo=UTC)
TOLERANCE = 0.04


@pytest.fixture(autouse=True)
def empty_lake() -> Iterator[None]:
    shutil.rmtree(Path(LAKE_URL), ignore_errors=True)
    lake.served_rows.clear()
    yield
    lake.served_rows.clear()


@given(parsers.parse('the lake scores the topic "{campaign}" with "{first}" at {one:f} and "{second}" at {two:f}'))
def scores(campaign: str, first: str, one: float, second: str, two: float) -> None:
    rows = [
        {"campaign": campaign, "content": content, "share": share, "computed_at": NOW}
        for content, share in ((first, one), (second, two))
    ]
    write_deltalake(VARIANT_SCORES.uri, pa.Table.from_pylist(rows), mode="overwrite")
    lake.served_rows.clear()


@when(
    parsers.parse('a publisher asks for the next variant of "{campaign}" in {hours:d} hours'),
    target_fixture="answers",
)
def ask_hourly(campaign: str, hours: int) -> list[tuple[NextVariant, NextVariant]]:
    units = [period_of(NOW + timedelta(hours=hour)) for hour in range(hours)]
    return [(next_variant(ENGAGEMENT, campaign, unit), next_variant(ENGAGEMENT, campaign, unit)) for unit in units]


@when(parsers.parse('a publisher asks for the next variant of "{campaign}"'), target_fixture="asked")
def ask(campaign: str) -> httpx.Response:
    return TestClient(app).get(f"/engagement/variants/topics/{campaign}")


@then(parsers.parse("about {percent:d} % of the answers ask for a new idea"))
def new_ideas(answers: list[tuple[NextVariant, NextVariant]], percent: int) -> None:
    fresh = sum(first.content is None for first, _ in answers)
    assert fresh / len(answers) == pytest.approx(percent / 100, abs=TOLERANCE)


@then(parsers.parse('"{more}" is posted more often than "{less}"'))
def follows(answers: list[tuple[NextVariant, NextVariant]], more: str, less: str) -> None:
    posted = Counter(first.content for first, _ in answers)
    assert posted[more] > posted[less] > 0


@then("every answer within one hour is the same")
def stable(answers: list[tuple[NextVariant, NextVariant]]) -> None:
    assert all(first == second for first, second in answers)


@then("every answer asks for a new idea")
def only_new(answers: list[tuple[NextVariant, NextVariant]]) -> None:
    assert all(first.content is None for first, _ in answers)


@then("they are turned away")
def turned_away(asked: httpx.Response) -> None:
    assert asked.status_code == httpx.codes.UNPROCESSABLE_ENTITY
