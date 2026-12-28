import json
from collections import Counter
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Any

import numpy as np
import pytest
import respx
from experimentation_toolkit import PrimaryMetric, Verdict, in_holdout
from pyspark.sql import DataFrame, SparkSession
from pyspark.sql.types import LongType, StringType, StructField, StructType, TimestampType
from pytest_bdd import given, parsers, scenarios, then, when

from retrospeedlab.addresses import API_URL
from retrospeedlab.backend.engagement.assignment import period_of
from retrospeedlab.experiments import HOLDOUT_SHARE, MUSIC_GOALS, Experiment, Scope
from retrospeedlab.lake.engagement import plan
from retrospeedlab.lake.engagement.analysis import (
    AB,
    HOLDOUT,
    Arms,
    Finding,
    balanced,
    judged_all,
    mean_finding,
    rate_finding,
)
from retrospeedlab.lake.engagement.channel import channel_outcomes
from retrospeedlab.lake.engagement.events import engagement_events, umami_events
from retrospeedlab.lake.engagement.findings import holdout_findings, stream_findings
from retrospeedlab.lake.engagement.plan import choices, plan_rows, settled, with_primaries
from retrospeedlab.lake.engagement.posterior import BETA, GAMMA, Totals, posteriors, ranked
from retrospeedlab.lake.engagement.ranking import RANKING, ranking_rows, surface_totals
from retrospeedlab.lake.engagement.shipped import SHIPPED, shipped_winners
from retrospeedlab.lake.engagement.stream import chat_minutes, exposure_rows, twitch_minutes
from retrospeedlab.lake.engagement.umami import hours_to_load
from retrospeedlab.lake.settings import EngagementSettings, EngagementSurface, Settings

NOW = datetime(2026, 11, 16, 12, 5, tzinfo=UTC)
FLOOR = 0.3
EVENT = StructType(
    [
        StructField("event_id", LongType(), True),
        StructField("topic", StringType(), False),
        StructField("key", StringType(), False),
        StructField("event_at", TimestampType(), False),
        StructField("payload", StringType(), False),
    ]
)
scenarios("features/music_round_plan.feature")
scenarios("features/powered_test_finishes.feature")
scenarios("features/music_round_mutes.feature")
RECORD = StructType([StructField("body", StringType(), False)])
POSTS = "post string, engagement_24h long, followers_24h long"


@dataclass(frozen=True, slots=True)
class JudgedPlan:
    winners: dict[str, str | None]
    rows: dict[object, tuple[object, ...]]


def games(clicks: dict[str, int]) -> list[Totals]:
    return [Totals(game, 1000.0, float(clicked)) for game, clicked in clicks.items()]


def test_the_most_engaging_item_leads_most_and_every_item_keeps_its_floor() -> None:
    found = posteriors(games({"comet_courier": 90, "drumfort": 40, "sumspire": 10}), BETA, 10)
    order = ranked(found, FLOOR, 4000, np.random.default_rng(1))
    shares = {item.posterior.totals.item: item.share for item in order}

    assert sum(shares.values()) == pytest.approx(1.0)
    assert max(shares, key=lambda game: shares[game]) == "comet_courier"
    assert min(shares.values()) >= FLOOR / 3
    assert [item.rank for item in order] == [1, 2, 3]
    assert all(item.posterior.interval()[0] < item.posterior.mean < item.posterior.interval()[1] for item in order)


def test_without_data_every_item_leads_about_equally_often() -> None:
    found = posteriors(games(dict.fromkeys(("a", "b", "c", "d"), 0)), BETA, 10)
    rng = np.random.default_rng(2)
    leaders = Counter(
        next(item.posterior.totals.item for item in ranked(found, FLOOR, 500, rng) if item.sampled_rank == 1)
        for _ in range(800)
    )
    assert set(leaders) == {"a", "b", "c", "d"}
    assert min(leaders.values()) > 120


def test_a_count_posterior_learns_messages_per_minute() -> None:
    found = posteriors([Totals("run", 600.0, 1200.0), Totals("search", 600.0, 300.0)], GAMMA, 10)
    assert found[0].mean == pytest.approx(2.0, rel=0.02)
    assert found[0].interval()[0] > found[1].interval()[1]


def test_umami_hours_load_once_and_catch_up_at_most_the_backfill() -> None:
    assert hours_to_load(None, NOW, 2) == [
        datetime(2026, 11, 16, 10, tzinfo=UTC),
        datetime(2026, 11, 16, 11, tzinfo=UTC),
    ]
    assert hours_to_load("2026-11-16T12:00:00+00:00", NOW, 2) == []


def events(spark: SparkSession, rows: list[tuple[str, str, datetime, dict[str, Any]]]) -> DataFrame:
    found = [(index, topic, key, at, json.dumps(payload)) for index, (topic, key, at, payload) in enumerate(rows)]
    return spark.createDataFrame(found, EVENT)


def exposure(item: str, game: str, start: str, end: str) -> dict[str, Any]:
    return {
        "surface": "stream_scenes",
        "item": item,
        "game": game,
        "arm": "adaptive",
        "started_at": f"2026-11-16T{start}Z",
        "ended_at": f"2026-11-16T{end}Z",
        "variants": {"title_style": "challenge"},
    }


def chat(minute: str, messages: int) -> tuple[str, str, datetime, dict[str, Any]]:
    payload = {"channel": "retrospeedlab", "minute": f"2026-11-16T{minute}:00+00:00", "messages": messages}
    return ("chat.events", "retrospeedlab", NOW, payload)


def twitch(minute: str, viewers: int, followers: int) -> tuple[str, str, datetime, dict[str, Any]]:
    payload = {"minute": f"2026-11-16T{minute}:00+00:00", "live": True, "viewers": viewers, "followers": followers}
    return ("twitch.minutes", "retrospeedlab", NOW, payload)


def no_posts(spark: SparkSession) -> DataFrame:
    return spark.createDataFrame([], POSTS)


def channel(shown: DataFrame, searched: DataFrame) -> DataFrame:
    return channel_outcomes(exposure_rows(shown), twitch_minutes(searched), chat_minutes(searched))


def test_exposures_are_joined_with_the_chat_minutes_they_overlap(spark: SparkSession) -> None:
    shown = events(
        spark, [("stream.exposures", "stream_scenes", NOW, exposure("run", "drumfort", "10:00:30", "10:02:00"))]
    )
    heard = chat_minutes(events(spark, [chat("10:00", 4), chat("10:01", 6), chat("10:02", 50)]).drop("event_id"))
    records = spark.createDataFrame([], RECORD)
    found = {
        (row["surface"], row["item"]): (row["exposures"], row["outcomes"])
        for row in engagement_events(
            records, shown, heard, channel(shown, shown.drop("event_id")), no_posts(spark), NOW, 28
        ).collect()
    }
    assert found[("stream_scenes", "run")] == pytest.approx((1.5, 8.0))
    assert found[("stream_games", "drumfort")] == pytest.approx((1.5, 8.0))


def test_umami_cells_count_views_and_clicks_per_item_and_arm(spark: SparkSession) -> None:
    def body(event: str, cells: dict[str, int]) -> tuple[str]:
        return (json.dumps({"site": "www", "event": event, "hour": "2026-11-16T10:00:00+00:00", "cells": cells}),)

    records = spark.createDataFrame(
        [
            body("rank-view", {"home_games|adaptive|drumfort": 40, "home_games|bogus|drumfort": 3}),
            body("rank-click", {"home_games|adaptive|drumfort": 5, "home_games|fixed|sumspire": 2}),
        ],
        RECORD,
    )
    found = {(row["arm"], row["item"]): (row["exposures"], row["outcomes"]) for row in umami_events(records).collect()}
    assert found == {("adaptive", "drumfort"): (40.0, 5.0), ("fixed", "sumspire"): (2.0, 2.0)}


def test_games_started_after_a_games_card_click_count_for_its_plays(spark: SparkSession) -> None:
    def body(event: str, cells: dict[str, int]) -> tuple[str]:
        return (json.dumps({"site": "games", "event": event, "hour": "2026-11-16T10:00:00+00:00", "cells": cells}),)

    records = spark.createDataFrame(
        [
            body("rank-view", {"games_cards|adaptive|drumfort": 40, "home_games|adaptive|drumfort": 9}),
            body("rank-click", {"games_cards|adaptive|drumfort": 5}),
            body("rank-start", {"games_cards|adaptive|drumfort": 3, "games_cards|bogus|drumfort": 1}),
        ],
        RECORD,
    )
    found = {
        (row["surface"], row["item"]): (row["exposures"], row["outcomes"]) for row in umami_events(records).collect()
    }
    assert found == {
        ("games_cards", "drumfort"): (40.0, 5.0),
        ("games_cards_plays", "drumfort"): (40.0, 3.0),
        ("home_games", "drumfort"): (9.0, 0.0),
    }


def test_games_started_after_the_home_pages_games_link_count_for_its_section(spark: SparkSession) -> None:
    def body(site: str, event: str, cells: dict[str, int]) -> tuple[str]:
        return (json.dumps({"site": site, "event": event, "hour": "2026-11-16T10:00:00+00:00", "cells": cells}),)

    records = spark.createDataFrame(
        [
            body("www", "rank-view", {"home_sections|adaptive|boards": 30, "home_sections|adaptive|trailer": 20}),
            body("www", "rank-click", {"home_sections|adaptive|boards": 4}),
            body("games", "rank-start", {"home_sections|adaptive|boards": 2}),
        ],
        RECORD,
    )
    found = {
        (row["surface"], row["item"]): (row["exposures"], row["outcomes"]) for row in umami_events(records).collect()
    }
    assert found == {
        ("home_sections", "boards"): (30.0, 4.0),
        ("home_sections", "trailer"): (20.0, 0.0),
        ("home_sections_plays", "boards"): (30.0, 2.0),
        ("home_sections_plays", "trailer"): (20.0, 0.0),
    }


def test_promotion_posts_join_their_newest_numbers(spark: SparkSession) -> None:
    published = {"kind": "record", "published": "2026-11-16T09:10:00+00:00"}
    first = {"kind": "record", "likes": 1, "reposts": 0, "replies": 0}
    newest = {"kind": "record", "likes": 7, "reposts": 2, "replies": None}
    posted = events(
        spark,
        [
            ("promotion.drafts", "17", NOW, published),
            ("promotion.metrics", "17", NOW, first),
            ("promotion.metrics", "17", NOW, newest),
            ("promotion.metrics", "18", NOW, {"kind": "lab", "likes": 3}),
        ],
    )
    searched = posted.drop("event_id")
    found = engagement_events(
        spark.createDataFrame([], RECORD),
        posted,
        chat_minutes(searched),
        channel(posted, searched),
        no_posts(spark),
        NOW,
        28,
    )
    assert [(row["item"], row["exposures"], row["outcomes"]) for row in found.collect()] == [("record", 1.0, 9.0)]


def test_every_catalog_game_is_ranked_even_before_it_was_seen(spark: SparkSession, settings: Settings) -> None:
    seen = spark.createDataFrame(
        [("home_games", "drumfort", "fixed", NOW, 300.0, 30.0)],
        "surface string, item string, arm string, hour timestamp, exposures double, outcomes double",
    )
    totals = surface_totals(seen, ["drumfort", "sumspire", "comet_courier"], settings.engagement)
    rows = spark.createDataFrame(ranking_rows(totals, settings.engagement, NOW), RANKING).collect()
    assert sorted(row["item"] for row in rows if row["surface"] == "home_games") == [
        "comet_courier",
        "drumfort",
        "sumspire",
    ]
    assert sorted(row["sampled_rank"] for row in rows if row["surface"] == "home_games") == [1, 2, 3]
    assert {row["period"].astimezone(UTC) for row in rows} == {datetime(2026, 11, 16, 13, tzinfo=UTC)}


def test_a_clear_ab_result_names_a_winner_and_a_mismatch_never_does() -> None:
    arms = Arms("cta_copy", AB, "watch_live", "beat_the_ai", 0.5)
    clear = rate_finding(arms, "click_rate", True, (40, 1000), (90, 1000), 200)
    skewed = rate_finding(
        Arms("hero_text", AB, "current", "challenge", 0.5), "click_rate", True, (40, 1000), (90, 1400), 200
    )
    thin = rate_finding(
        Arms("holdout_home_games", HOLDOUT, "holdout", "adaptive", 0.12), "click_rate", True, (1, 20), (9, 150), 200
    )
    judged = {item.finding.arms.experiment: item for item in judged_all([clear, skewed, thin])}

    assert (judged["cta_copy"].verdict, judged["cta_copy"].winner) == (Verdict.BETTER, "beat_the_ai")
    assert (judged["hero_text"].verdict, judged["hero_text"].winner) == (Verdict.MISMATCH, None)
    assert (judged["holdout_home_games"].verdict, judged["holdout_home_games"].winner) == (Verdict.TOO_FEW, None)


def test_a_winner_whose_guardrail_is_worse_is_withheld_and_a_kept_control_is_not() -> None:
    arms = Arms("win_dialog", AB, "current", "compact", 0.5)
    signins = rate_finding(arms, "signin_rate", True, (40, 1000), (90, 1000), 200)
    fewer_saved = rate_finding(arms, "saved_rate", False, (300, 1000), (150, 1000), 200)
    fewer_signins = rate_finding(arms, "signin_rate", True, (90, 1000), (40, 1000), 200)

    harmed = {item.finding.metric: item for item in judged_all([signins, fewer_saved])}
    kept = {item.finding.metric: item for item in judged_all([fewer_signins, fewer_saved])}

    assert (harmed["signin_rate"].verdict, harmed["signin_rate"].winner) == (Verdict.BETTER, None)
    assert kept["signin_rate"].winner == "current"


def site_test(name: str, views: int) -> Finding:
    return rate_finding(
        Arms(name, AB, "a", "b", 0.5), "click_rate", True, (views // 10, views), (views // 10, views), 200
    )


def stream_test(name: str, treatment: float) -> Finding:
    control = [1.0, 1.2] * 165
    return mean_finding(Arms(name, AB, "a", "b", 0.5), "average_viewers", True, control, [treatment] * 330, 12)


@respx.mock
def test_the_plan_reads_the_winners_the_backend_shipped_and_skips_retired_tests() -> None:
    answer = {"title_style": "facts", "retired_test": "old"}
    respx.get(f"{API_URL}{SHIPPED}").respond(json=answer)

    assert shipped_winners() == {"title_style": "facts"}


def planned(findings: list[Finding], engagement: EngagementSettings, now: datetime) -> list[tuple[object, ...]]:
    chosen = choices(findings, {}, engagement, now)
    return plan_rows(judged_all(with_primaries(findings, chosen)), chosen, {}, engagement, now)


def test_a_shipped_test_whose_blocks_are_skewed_no_longer_keeps_a_new_test_queued(
    monkeypatch: pytest.MonkeyPatch, settings: Settings
) -> None:
    stream = {name: Experiment(Scope.TIME, ("a", "b"), ("average_viewers",)) for name in ("title", "story")}
    monkeypatch.setattr(plan, "EXPERIMENTS", stream)
    skewed = mean_finding(Arms("title", AB, "a", "b", 0.5), "average_viewers", True, [1.0, 1.2] * 260, [1.1] * 230, 12)
    unseen = mean_finding(Arms("story", AB, "a", "b", 0.5), "average_viewers", True, [], [], 12)
    findings = [skewed, unseen]
    chosen = choices(findings, {}, settings.engagement, NOW)
    judged = settled(judged_all(with_primaries(findings, chosen)), chosen, {"title": "a"}, settings.engagement, NOW)
    rows = plan_rows(judged, chosen, {"title": "a"}, settings.engagement, NOW)

    assert {row[0]: row[2] for row in rows} == {"title": "decided", "story": "running"}


def test_the_plan_runs_what_decides_in_time_and_the_closest_test_when_nothing_does(
    monkeypatch: pytest.MonkeyPatch, settings: Settings
) -> None:
    site = {name: Experiment(Scope.VISIT, ("a", "b"), ("click",)) for name in ("cta", "hero")}
    stream = {name: Experiment(Scope.TIME, ("a", "b"), ("average_viewers",)) for name in ("title", "overlay")}
    monkeypatch.setattr(plan, "EXPERIMENTS", {**site, **stream})
    engagement = settings.engagement
    findings = [site_test("cta", 40), site_test("hero", 20), stream_test("title", 1.1), stream_test("overlay", 2.0)]
    rows = {row[0]: row for row in planned(findings, engagement, datetime(2026, 11, 26, tzinfo=UTC))}

    assert {name: row[2] for name, row in rows.items()} == {
        "cta": "running",
        "hero": "queued",
        "title": "running",
        "overlay": "decided",
    }
    assert rows["cta"][3] == "click_rate" and rows["title"][3] == "average_viewers"
    assert rows["cta"][6] == 20.0 and rows["cta"][9] is None
    assert rows["title"][9] == 0.0 and rows["title"][10] == 0.05
    grown = [site_test("cta", 40000), site_test("hero", 20000)]
    assert [row[2] for row in planned([*grown, *findings[2:]], engagement, datetime.now(UTC))][:2] == [
        "running",
        "running",
    ]


@given(parsers.parse("the site test {name} with {views:d} visits"), target_fixture="experiments")
def given_site_test(monkeypatch: pytest.MonkeyPatch, name: str, views: int) -> dict[str, Finding]:
    monkeypatch.setattr(plan, "EXPERIMENTS", {name: Experiment(Scope.VISIT, ("a", "b"), ("click",))})
    return {name: site_test(name, views)}


@given(parsers.parse("the music round {name} that nobody has played yet"))
def given_unplayed_round(experiments: dict[str, Finding], name: str) -> None:
    music = Experiment(Scope.VISIT, ("current", "express_lane"), MUSIC_GOALS)
    plan.EXPERIMENTS[name] = music
    experiments[name] = rate_finding(Arms(name, AB, *music.variants, 0.5), "kept_rate", True, (0, 0), (0, 0), 200)


@when("the lake plans the experiments", target_fixture="rows")
def when_planned(experiments: dict[str, Finding], settings: Settings) -> dict[object, tuple[object, ...]]:
    return {row[0]: row for row in planned(list(experiments.values()), settings.engagement, NOW)}


@given(parsers.parse("the stream test {name} with no clear change"), target_fixture="experiments")
def given_powered_stream_test(monkeypatch: pytest.MonkeyPatch, name: str) -> dict[str, Finding]:
    monkeypatch.setattr(plan, "EXPERIMENTS", {name: Experiment(Scope.TIME, ("a", "b"), ("average_viewers",))})
    return {name: stream_test(name, 1.1)}


@given(parsers.parse("the stream test {name} with too few blocks"), target_fixture="experiments")
def given_short_stream_test(monkeypatch: pytest.MonkeyPatch, name: str) -> dict[str, Finding]:
    monkeypatch.setattr(plan, "EXPERIMENTS", {name: Experiment(Scope.TIME, ("a", "b"), ("average_viewers",))})
    arms = Arms(name, AB, "a", "b", 0.5)
    return {name: mean_finding(arms, "average_viewers", True, [1.0, 3.0] * 10, [2.0] * 20, 12)}


MUTES = {"more": ((100, 1000), (200, 1000)), "less": ((200, 1000), (100, 1000))}


@given(
    parsers.parse("the music round {name} whose new take is kept more and muted {change}"),
    target_fixture="experiments",
)
def given_muted_round(monkeypatch: pytest.MonkeyPatch, name: str, change: str) -> dict[str, Finding]:
    music = Experiment(Scope.VISIT, ("current", "express_lane"), MUSIC_GOALS)
    monkeypatch.setattr(plan, "EXPERIMENTS", {name: music})
    arms = Arms(name, AB, *music.variants, 0.5)
    control, treatment = MUTES[change]
    kept = rate_finding(arms, "kept_rate", True, (300, 1000), (450, 1000), 200)
    return {name: kept, f"{name}_muted": rate_finding(arms, "muted_rate", False, control, treatment, 200)}


@when("the lake judges and plans the experiments", target_fixture="judged_plan")
def when_judged_and_planned(experiments: dict[str, Finding], settings: Settings) -> JudgedPlan:
    findings = list(experiments.values())
    chosen = choices(findings, {}, settings.engagement, NOW)
    judged = settled(judged_all(with_primaries(findings, chosen)), chosen, {}, settings.engagement, NOW)
    rows = {row[0]: row for row in plan_rows(judged, chosen, {}, settings.engagement, NOW)}
    winners = {item.finding.arms.experiment: item.winner for item in judged if item.finding.primary}
    return JudgedPlan(winners, rows)


@then(parsers.parse("{name} is {status} on the {surface} surface after judging"))
def then_judged_on(judged_plan: JudgedPlan, name: str, status: str, surface: str) -> None:
    assert (judged_plan.rows[name][1], judged_plan.rows[name][2]) == (surface, status)


@then(parsers.parse("{name} keeps its control {control}"))
def then_keeps_control(judged_plan: JudgedPlan, name: str, control: str) -> None:
    assert judged_plan.winners[name] == control


@then(parsers.parse("{name} has no winner"))
def then_no_winner(judged_plan: JudgedPlan, name: str) -> None:
    assert judged_plan.winners[name] is None


@then(parsers.parse("{name} does not ship {variant}"))
def then_not_shipped(judged_plan: JudgedPlan, name: str, variant: str) -> None:
    assert judged_plan.winners[name] != variant


@then(parsers.parse("{name} ships {variant}"))
def then_shipped(judged_plan: JudgedPlan, name: str, variant: str) -> None:
    assert judged_plan.winners[name] == variant


@then(parsers.parse("{name} is {status} on the {surface} surface"))
def then_planned_on(rows: dict[object, tuple[object, ...]], name: str, status: str, surface: str) -> None:
    assert (rows[name][1], rows[name][2]) == (surface, status)


def stream_metric(metric: str, control: list[float], treatment: list[float]) -> Finding:
    return mean_finding(Arms("title", AB, "a", "b", 0.5), metric, False, control, treatment, 12)


def test_a_stream_test_judges_the_metric_that_decides_soonest_and_switches_only_when_clearly_faster(
    monkeypatch: pytest.MonkeyPatch,
    settings: Settings,
) -> None:
    metrics = ("chat_messages_per_block", "new_followers_per_block", "average_viewers")
    monkeypatch.setattr(plan, "EXPERIMENTS", {"title": Experiment(Scope.TIME, ("a", "b"), metrics)})
    engagement = settings.engagement
    first, later = datetime(2026, 11, 26, tzinfo=UTC), datetime(2026, 12, 3, tzinfo=UTC)
    chat = stream_metric(metrics[0], [0.0, 2.0, 1.0, 3.0] * 25, [1.0, 2.0, 2.0, 3.0] * 25)
    follows = stream_metric(metrics[1], [0.0] * 100, [0.0] * 100)
    viewers = stream_metric(metrics[2], [1.0, 2.4] * 50, [1.0, 2.4] * 50)

    chosen = choices([chat, follows, viewers], {}, engagement, first)["title"]
    assert (chosen.metric, chosen.since) == ("average_viewers", first)
    judged = judged_all(with_primaries([chat, follows, viewers], {"title": chosen}))
    assert [item.finding.metric for item in judged if item.finding.primary] == ["average_viewers"]

    kept = choices(
        [chat, follows, viewers], {"title": PrimaryMetric(metric=metrics[0], since=first)}, engagement, later
    )["title"]
    assert (kept.metric, kept.since) == (metrics[0], first)
    steady = stream_metric(metrics[2], [1.0, 1.02] * 50, [1.0, 1.02] * 50)
    moved = choices(
        [chat, follows, steady], {"title": PrimaryMetric(metric=metrics[0], since=first)}, engagement, later
    )["title"]
    assert (moved.metric, moved.since) == ("average_viewers", later)
    twin = stream_metric(metrics[1], [0.0, 2.0, 1.0, 3.0] * 25, [1.0, 2.0, 2.0, 3.0] * 25)
    tied = choices([chat, twin], {}, engagement, first)["title"]
    assert tied.metric == metrics[0]


def test_the_holdout_share_is_checked_for_a_sample_ratio_mismatch() -> None:
    arms = Arms("holdout_home_games", HOLDOUT, "holdout", "adaptive", 0.12)
    assert balanced(rate_finding(arms, "click_rate", True, (12, 1200), (88, 8800), 200).srm)
    assert not balanced(rate_finding(arms, "click_rate", True, (50, 5000), (50, 5000), 200).srm)


def test_a_scene_running_into_the_next_block_leaves_that_block_one_arm(spark: SparkSession, settings: Settings) -> None:
    started = {**exposure("run", "drumfort", "10:20:00", "10:40:00"), "variants": {"title_style": "facts"}}
    switched = exposure("run", "drumfort", "10:40:00", "11:00:00")
    shown = events(spark, [("stream.exposures", "stream_scenes", NOW, scene) for scene in (started, switched)])
    heard = events(spark, [chat("10:35", 3), chat("10:45", 5)]).drop("event_id")
    found = stream_findings(exposure_rows(shown), twitch_minutes(heard), chat_minutes(heard), settings.engagement)
    chat_blocks = next(item for item in found if item.arms.experiment == "title_style" and item.primary)
    assert (chat_blocks.control_n, chat_blocks.treatment_n) == (1, 1)


def test_old_exposures_fall_out_of_the_window(spark: SparkSession) -> None:
    old = NOW - timedelta(days=40)
    shown = events(
        spark, [("stream.exposures", "stream_scenes", old, exposure("run", "drumfort", "10:00:00", "10:01:00"))]
    )
    searched = shown.drop("event_id")
    found = engagement_events(
        spark.createDataFrame([], RECORD),
        shown,
        chat_minutes(searched),
        channel(shown, searched),
        no_posts(spark),
        NOW,
        28,
    )
    assert found.count() == 0


def test_a_twitch_channel_turn_gets_its_viewers_followers_and_chat(spark: SparkSession) -> None:
    turn: dict[str, Any] = {
        **exposure("science_proof", "drumfort", "10:00:00", "10:03:00"),
        "surface": "twitch_channel",
        "variants": {},
    }
    shown = events(
        spark,
        [
            ("stream.exposures", "twitch_channel", NOW, turn),
            ("stream.exposures", "twitch_channel", NOW, turn),
            ("stream.exposures", "stream_scenes", NOW, exposure("run", "drumfort", "10:00:00", "10:03:00")),
        ],
    )
    searched = events(
        spark,
        [
            twitch("10:00", 10, 100),
            twitch("10:01", 20, 101),
            twitch("10:02", 30, 103),
            twitch("10:03", 90, 140),
            chat("10:00", 4),
            chat("10:01", 6),
            chat("10:02", 2),
        ],
    ).drop("event_id")
    outcomes = channel(shown, searched).collect()
    assert len(outcomes) == 1
    measured = outcomes[0].asDict()
    assert (measured["item"], measured["arm"], measured["game"]) == ("science_proof", "adaptive", "drumfort")
    assert measured["hours"] == pytest.approx(0.05)
    assert (measured["average_viewers"], measured["peak_viewers"]) == pytest.approx((20.0, 30.0))
    assert (measured["new_followers"], measured["followers_per_hour"]) == pytest.approx((3.0, 60.0))
    assert (measured["chat_messages"], measured["chat_per_viewer_hour"]) == pytest.approx((12.0, 12.0))

    found = {
        (row["surface"], row["item"]): (row["exposures"], row["outcomes"])
        for row in engagement_events(
            spark.createDataFrame([], RECORD),
            shown,
            chat_minutes(searched),
            channel(shown, searched),
            no_posts(spark),
            NOW,
            28,
        ).collect()
    }
    assert found[("twitch_channel", "science_proof")] == pytest.approx((0.05, 3.0))
    assert set(found) == {("twitch_channel", "science_proof"), ("stream_scenes", "run"), ("stream_games", "drumfort")}


def bluesky_draft(key: str, url: str, dimensions: dict[str, str] | None) -> dict[str, Any]:
    copy: dict[str, Any] = (
        {"text": "22.48 s."} if dimensions is None else {"text": "22.48 s.", "dimensions": dimensions}
    )
    published = "2026-11-16T09:10:00+00:00"
    return {"channel": "bluesky", "status": "published", "url": url, "copy": copy, "published": published, "id": key}


def test_bluesky_dimensions_earn_their_posts_engagement_at_a_day_per_audience(spark: SparkSession) -> None:
    first = {"hook": "question", "media": "video"}
    second = {"hook": "number", "media": "video"}
    posted = events(
        spark,
        [
            ("promotion.drafts", "1", NOW, bluesky_draft("1", "https://bsky.app/profile/lab/post/3ma", first)),
            ("promotion.drafts", "2", NOW, bluesky_draft("2", "https://bsky.app/profile/lab/post/3mb", second)),
            ("promotion.drafts", "3", NOW, bluesky_draft("3", "https://bsky.app/profile/lab/post/3mc", None)),
            ("promotion.drafts", "4", NOW, bluesky_draft("4", "https://bsky.app/profile/lab/post/3md", first)),
        ],
    )
    posts = spark.createDataFrame([("3ma", 6, 50), ("3mb", 9, 100), ("3mc", 40, 100), ("3md", None, 100)], POSTS)
    searched = posted.drop("event_id")
    found = {
        (row["surface"], row["item"]): (row["exposures"], row["outcomes"])
        for row in engagement_events(
            spark.createDataFrame([], RECORD), posted, chat_minutes(searched), channel(posted, searched), posts, NOW, 28
        ).collect()
        if row["surface"].startswith("bluesky_")
    }
    assert found == pytest.approx(
        {
            ("bluesky_hook", "question"): (0.5, 6.0),
            ("bluesky_hook", "number"): (1.0, 9.0),
            ("bluesky_media", "video"): (1.5, 15.0),
        }
    )


def short_draft(dimensions: dict[str, str]) -> dict[str, Any]:
    copy = {"title": "8.6 s gone", "dimensions": dimensions}
    return {"channel": "youtube", "status": "published", "copy": copy, "published": "2026-11-12T16:00:00+00:00"}


def short_views(key: str, measured: str, views: int) -> tuple[str, str, datetime, dict[str, Any]]:
    return ("promotion.metrics", key, NOW, {"draft_id": key, "views": views, "measured": measured})


def test_short_hook_styles_earn_each_shorts_views_two_days_after_it_went_public(spark: SparkSession) -> None:
    posted = events(
        spark,
        [
            ("promotion.drafts", "1", NOW, short_draft({"hook": "question"})),
            ("promotion.drafts", "2", NOW, short_draft({"hook": "number"})),
            short_views("1", "2026-11-13T16:00:00+00:00", 40),
            short_views("1", "2026-11-14T17:00:00+00:00", 300),
            short_views("1", "2026-11-15T17:00:00+00:00", 900),
            short_views("2", "2026-11-14T18:00:00+00:00", 120),
        ],
    )
    searched = posted.drop("event_id")
    found = {
        (row["surface"], row["item"]): (row["exposures"], row["outcomes"])
        for row in engagement_events(
            spark.createDataFrame([], RECORD),
            posted,
            chat_minutes(searched),
            channel(posted, searched),
            no_posts(spark),
            NOW,
            28,
        ).collect()
        if row["surface"].startswith("youtube_")
    }
    assert found == pytest.approx(
        {("youtube_hook", "question"): (1.0, 300.0), ("youtube_hook", "number"): (1.0, 120.0)}
    )


def test_a_posts_call_to_action_and_a_shorts_ending_earn_the_games_started_from_their_links(
    spark: SparkSession,
) -> None:
    def goals(cells: dict[str, int]) -> tuple[str]:
        hour = "2026-11-16T10:00:00+00:00"
        return (json.dumps({"site": "games", "event": "variant-goal", "hour": hour, "cells": cells}),)

    posted = events(
        spark,
        [
            (
                "promotion.drafts",
                "1",
                NOW,
                bluesky_draft("1", "https://bsky.app/profile/lab/post/3ma", {"cta": "race"}),
            ),
            (
                "promotion.drafts",
                "2",
                NOW,
                bluesky_draft("2", "https://bsky.app/profile/lab/post/3mb", {"cta": "race"}),
            ),
            (
                "promotion.drafts",
                "3",
                NOW,
                bluesky_draft("3", "https://bsky.app/profile/lab/post/3mc", {"cta": "none"}),
            ),
            ("promotion.drafts", "4", NOW, short_draft({"hook": "question", "ending": "beat"})),
        ],
    )
    records = spark.createDataFrame(
        [
            goals({"bluesky_cta|race|started": 3, "bluesky_cta|race|saved": 1, "youtube_ending|beat|started": 2}),
            goals({"youtube_ending|race|started": 1, "cta_copy|beat_the_ai|started": 4}),
        ],
        RECORD,
    )
    searched = posted.drop("event_id")
    found = {
        (row["surface"], row["item"]): (row["exposures"], row["outcomes"])
        for row in engagement_events(
            records, posted, chat_minutes(searched), channel(posted, searched), no_posts(spark), NOW, 28
        ).collect()
        if row["surface"].endswith("_plays")
    }
    assert found == pytest.approx(
        {
            ("bluesky_cta_plays", "race"): (2.0, 3.0),
            ("bluesky_cta_plays", "none"): (1.0, 0.0),
            ("youtube_ending_plays", "beat"): (1.0, 2.0),
        }
    )


SIMULATED_HOURS = 400
LAGGING_MINUTES = 10.0
MINUTES_PER_HOUR = 60.0
ENGAGEMENT_COLUMNS = "surface string, item string, arm string, hour timestamp, exposures double, outcomes double"


def test_a_stream_holding_out_its_hours_is_judged_at_the_holdout_share_although_rankings_lag_into_the_next_hour(
    spark: SparkSession, settings: Settings
) -> None:
    start = datetime(2026, 11, 1, tzinfo=UTC)
    hours = [start + timedelta(hours=index) for index in range(SIMULATED_HOURS)]
    arms = [
        HOLDOUT if in_holdout(surface="stream_scenes", unit=period_of(hour), share=HOLDOUT_SHARE) else "adaptive"
        for hour in hours
    ]
    rows = [
        row
        for index, (hour, arm) in enumerate(zip(hours, arms, strict=True))
        for row in (
            ("stream_scenes", "run", arm, hour, MINUTES_PER_HOUR - LAGGING_MINUTES, 2.0),
            ("stream_scenes", "run", arms[index - 1], hour, LAGGING_MINUTES, 1.0),
        )
        if index > 0 or row[2] == arm
    ]

    [finding] = holdout_findings(spark.createDataFrame(rows, ENGAGEMENT_COLUMNS), settings.engagement)[1:]

    held = finding.control_n / (finding.control_n + finding.treatment_n)
    assert finding.arms.experiment == "holdout_stream_scenes"
    assert finding.control_n + finding.treatment_n == SIMULATED_HOURS
    assert held == pytest.approx(arms.count(HOLDOUT) / SIMULATED_HOURS)
    assert held == pytest.approx(HOLDOUT_SHARE, abs=0.03)
    assert balanced(finding.srm)


TURN_HOURS = 2
TURNS = 240


def test_twitch_channel_turns_in_both_arms_are_judged_as_the_channel_holdout(
    spark: SparkSession, settings: Settings
) -> None:
    surface = EngagementSurface(family="gamma", metric="follows_per_hour", holdout=True, catalog=False)
    engagement = settings.engagement.model_copy(update={"surfaces": {"twitch_channel": surface}})
    starts = [datetime(2026, 11, 1, tzinfo=UTC) + timedelta(hours=TURN_HOURS * index) for index in range(TURNS)]
    rows = [
        (
            "twitch_channel",
            "science_proof",
            HOLDOUT if in_holdout(surface="twitch_channel", unit=period_of(start), share=HOLDOUT_SHARE) else "adaptive",
            start,
            float(TURN_HOURS),
            float(index % 3),
        )
        for index, start in enumerate(starts)
    ]

    [finding] = holdout_findings(spark.createDataFrame(rows, ENGAGEMENT_COLUMNS), engagement)

    assert (finding.arms.experiment, finding.metric) == ("holdout_twitch_channel", "follows_per_hour")
    assert finding.result is not None and balanced(finding.srm)
