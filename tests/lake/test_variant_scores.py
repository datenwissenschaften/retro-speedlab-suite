from datetime import UTC, datetime
from functools import partial

import httpx
import pytest
import respx
from pyspark.sql import SparkSession
from pytest_bdd import given, parsers, scenarios, then, when

from retrospeedlab.lake.lake.tables import read
from retrospeedlab.lake.quality.gate import batch_gate
from retrospeedlab.lake.settings import Settings
from retrospeedlab.lake.sources.catalog import VARIANT_SCORES
from retrospeedlab.lake.sources.job import ingest_sources
from retrospeedlab.lake.sources.record import SnapshotSource
from retrospeedlab.lake.sources.registry import VARIANTS
from retrospeedlab.lake.sources.variants import umami_variants

scenarios("features/variant_scores.feature")

NOW = datetime(2026, 12, 8, 5, 0, tzinfo=UTC)
UMAMI = "https://umami.test/api"
Visitors = dict[str, dict[str, int]]


@pytest.fixture
def umami() -> Visitors:
    return {}


@given("Umami counted this week's visitors on www per utm_campaign and utm_content")
def counted(umami: Visitors, datatable: list[list[str]]) -> None:
    for campaign, content, visitors in datatable[1:]:
        umami.setdefault(campaign, {})[content] = int(visitors)


def metrics(umami: Visitors, request: httpx.Request) -> httpx.Response:
    params = request.url.params
    if params["type"] == "utmCampaign":
        found = {campaign: sum(contents.values()) for campaign, contents in umami.items()}
    else:
        found = umami[params["utmCampaign"]]
    return httpx.Response(200, json=[{"x": name, "y": visitors} for name, visitors in found.items()])


@when("the sources job runs")
def sources_job(spark: SparkSession, settings: Settings, umami: Visitors) -> None:
    with respx.mock:
        respx.post(f"{UMAMI}/auth/login").respond(json={"token": "token"})
        website = settings.sources.umami.website
        respx.get(f"{UMAMI}/websites/{website}/metrics").mock(side_effect=partial(metrics, umami))
        variants = SnapshotSource("umami", VARIANTS, lambda now: umami_variants(settings.sources.umami, now))
        ingest_sources(spark, settings.lake, batch_gate("sources"), [variants], [variants], NOW)


@pytest.fixture
def scores(spark: SparkSession, settings: Settings) -> dict[tuple[str, str], tuple[int, float]]:
    rows = read(spark, VARIANT_SCORES, settings.lake).collect()
    return {(row["campaign"], row["content"]): (row["visitors"], row["share"]) for row in rows}


@then(parsers.parse("the variant scores hold {count:d} variants with their visitors"))
def hold(scores: dict[tuple[str, str], tuple[int, float]], umami: Visitors, count: int) -> None:
    expected = {(campaign, content): v for campaign, contents in umami.items() for content, v in contents.items()}
    assert {key: visitors for key, (visitors, _) in scores.items()} == expected
    assert len(scores) == count


@then("the shares of each topic add up to 1")
def add_up(scores: dict[tuple[str, str], tuple[int, float]], umami: Visitors) -> None:
    for campaign in umami:
        assert sum(share for (topic, _), (_, share) in scores.items() if topic == campaign) == pytest.approx(1.0)


@then(parsers.parse('"{content}" has the larger share of the topic "{campaign}"'))
def larger(scores: dict[tuple[str, str], tuple[int, float]], content: str, campaign: str) -> None:
    shares = {name: share for (topic, name), (_, share) in scores.items() if topic == campaign}
    assert max(shares, key=shares.__getitem__) == content
