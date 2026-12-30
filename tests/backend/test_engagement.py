import asyncio
import shutil
from collections import Counter
from collections.abc import Callable, Iterator
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pyarrow as pa
import pytest
from deltalake import write_deltalake
from experimentation_toolkit import hashed_variant, in_holdout, switchback_block, switchback_variant
from fastapi.testclient import TestClient
from loguru import logger
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from retrospeedlab.backend.autonomy.switch import SWITCH_ID, AutonomySwitch
from retrospeedlab.backend.config import LAKE_URL, STREAM_API_KEY
from retrospeedlab.backend.database import engine
from retrospeedlab.backend.engagement import router as engagement_router
from retrospeedlab.backend.engagement import shipped
from retrospeedlab.backend.engagement.assignment import period_of
from retrospeedlab.backend.engagement.featured import STREAM_GAMES, featured, turn_weights
from retrospeedlab.backend.engagement.promotion import draft_order
from retrospeedlab.backend.engagement.ranking import Mode, ranking
from retrospeedlab.backend.engagement.settings import ENGAGEMENT, EngagementSettings
from retrospeedlab.backend.engagement.shipped import ExperimentWinner, ship_winners
from retrospeedlab.backend.engagement.variants import stream_variant, stream_variants, visit_variants
from retrospeedlab.backend.lakehouse import lake
from retrospeedlab.backend.lakehouse.lake import (
    CONTENT_RANKING,
    ENGAGEMENT_EXPERIMENTS,
    EXPERIMENT_PLAN,
    LakeTable,
    LakeUnavailable,
)
from retrospeedlab.backend.lakehouse.outbox import LakeEvent
from retrospeedlab.backend.main import app
from retrospeedlab.backend.promotion.event import LAB, RECORD, WEEKLY, PromotionEvent
from retrospeedlab.backend.twitch.channel_keeper import TWITCH_CHANNEL
from retrospeedlab.backend.twitch.profile import CHANNEL_ARMS
from retrospeedlab.experiments import BLOCK_MINUTES, HOLDOUT_SHARE

from .switches import SWITCHED_OFF

NOW = datetime(2026, 11, 16, 20, 15, tzinfo=UTC)
VISITS = [f"visit-{number:05d}" for number in range(4000)]
GAMES = ["comet_courier", "drumfort", "sumspire"]
MUSIC_ROUND = "music_comet_courier_r1"
SITE_TESTS = ("cta_copy", "hero_text", "win_dialog", MUSIC_ROUND)
STREAM_TESTS = ("title_style", "commentary_style", "overlay_emphasis", "story_intro")

client = TestClient(app)


@pytest.fixture(autouse=True)
def empty_lake() -> Iterator[None]:
    shutil.rmtree(Path(LAKE_URL), ignore_errors=True)
    lake.served_rows.clear()
    with Session(engine) as session:
        session.execute(delete(ExperimentWinner))
        session.commit()
    yield
    lake.served_rows.clear()


def switched_on() -> EngagementSettings:
    switches = SWITCHED_OFF.switches.model_copy(update=dict.fromkeys(type(SWITCHED_OFF.switches).model_fields, True))
    return SWITCHED_OFF.model_copy(update={"switches": switches})


def written(table: LakeTable, rows: list[dict[str, object]]) -> None:
    write_deltalake(table.uri, pa.Table.from_pylist(rows), mode="overwrite")
    lake.served_rows.clear()


def ranked(surface: str, items: list[str], computed_at: datetime) -> None:
    share = 1 / len(items)
    written(
        CONTENT_RANKING,
        [
            {"surface": surface, "item": item, "sampled_rank": rank, "share": share, "computed_at": computed_at}
            for rank, item in enumerate(items, start=1)
        ],
    )


def planned(statuses: dict[str, str]) -> None:
    written(
        EXPERIMENT_PLAN,
        [
            {
                "experiment": name,
                "surface": "site" if name in SITE_TESTS else "stream",
                "status": status,
                "metric": "click_rate" if name in SITE_TESTS else "average_viewers",
                "metric_since": NOW,
                "exposures_per_week": 17.0,
                "gathered_per_arm": 30,
                "needed_per_arm": 4000,
                "weeks_to_decision": None,
                "computed_at": NOW,
            }
            for name, status in statuses.items()
        ],
    )


def promotion_event(kind: str) -> PromotionEvent:
    return PromotionEvent(key=f"{kind}:1", kind=kind, game=None, facts=[], link="", footage=None)


def test_switched_off_every_surface_keeps_its_current_order() -> None:
    ranked("home_games", ["drumfort", "comet_courier"], NOW)
    for surface, settings in SWITCHED_OFF.surfaces.items():
        path = f"/engagement/rankings/{surface}" + ("/visits/visit-00001" if settings.scope == "visit" else "")
        if settings.scope == "turn":
            assert client.get(path).status_code == 404
            continue
        assert client.get(path).json() == {"surface": surface, "mode": "fixed", "reason": "switched off", "items": []}
    assert client.get("/engagement/featured", params={"games": GAMES}).json()["featured"] == GAMES[0]
    assert client.get("/engagement/variants/visits/visit-00001").json() == {"variants": {}, "shipped": {}}
    assert client.get("/engagement/variants/stream").json()["variants"] == {}
    events = [promotion_event(LAB), promotion_event(RECORD)]
    assert draft_order(SWITCHED_OFF, events, NOW) == events
    assert stream_variant(SWITCHED_OFF, "title_style", NOW) == "facts"


def test_an_exposure_is_not_kept_while_the_stream_signals_are_off() -> None:
    exposure = {
        "surface": "stream_scenes",
        "item": "run",
        "game": "comet_courier",
        "arm": "fixed",
        "started_at": "2026-11-16T10:00:00.000Z",
        "ended_at": "2026-11-16T10:02:30.000Z",
        "variants": {},
    }
    assert client.post("/engagement/exposures", json=exposure).status_code == 422
    answer = client.post("/engagement/exposures", json=exposure, headers={"X-API-Key": STREAM_API_KEY})
    assert answer.json() == {"kept": False}


def test_a_kept_exposure_lands_in_the_outbox(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(engagement_router, "ENGAGEMENT", switched_on())
    exposure = {
        "surface": "stream_clips",
        "item": "drumfort",
        "game": "drumfort",
        "arm": "adaptive",
        "started_at": "2026-11-16T10:00:00Z",
        "ended_at": "2026-11-16T10:00:40Z",
        "variants": {"overlay_emphasis": "highscore"},
    }
    answer = client.post("/engagement/exposures", json=exposure, headers={"X-API-Key": STREAM_API_KEY})
    assert answer.json() == {"kept": True}
    backwards = {**exposure, "ended_at": "2026-11-16T09:59:00Z"}
    assert (
        client.post("/engagement/exposures", json=backwards, headers={"X-API-Key": STREAM_API_KEY}).status_code == 422
    )
    with Session(engine) as session:
        kept = session.scalars(select(LakeEvent).where(LakeEvent.topic == "stream.exposures")).all()
    assert kept[-1].payload["item"] == "drumfort"


def test_the_holdout_takes_its_share_of_visits_and_stays_stable() -> None:
    held = [visit for visit in VISITS if in_holdout(surface="home_games", unit=visit, share=HOLDOUT_SHARE)]
    assert 0.10 < len(held) / len(VISITS) < 0.14
    assert held == [visit for visit in VISITS if in_holdout(surface="home_games", unit=visit, share=HOLDOUT_SHARE)]


def test_adaptive_follows_the_sampled_order_and_the_holdout_shuffles_it() -> None:
    items = [f"game_{number}" for number in range(8)]
    ranked("home_games", items, NOW - timedelta(hours=1))
    answers = [ranking(switched_on(), "home_games", visit, NOW) for visit in VISITS[:400]]
    adaptive = [answer for answer in answers if answer.mode is Mode.ADAPTIVE]
    held = [answer for answer in answers if answer.mode is Mode.HOLDOUT]
    assert all([item.item for item in answer.items] == items for answer in adaptive)
    assert held and any([item.item for item in answer.items] != items for answer in held)
    assert all(sorted(item.item for item in answer.items) == sorted(items) for answer in held)


def test_a_stale_or_missing_ranking_keeps_the_current_order() -> None:
    assert ranking(switched_on(), "home_games", "visit-00001", NOW).reason == "no ranking yet"
    ranked("home_games", ["drumfort"], NOW - timedelta(hours=7))
    answer = ranking(switched_on(), "home_games", "visit-00001", NOW)
    assert (answer.mode, answer.reason) == (Mode.FIXED, "the ranking of 2026-11-16 13:15 UTC is stale")


def test_every_game_of_a_turn_keeps_a_minimum_chance_to_be_featured() -> None:
    weights = turn_weights(GAMES, {"comet_courier": 0.98, "drumfort": 0.02}, SWITCHED_OFF.featured_floor)
    assert sum(weights) == pytest.approx(1)
    assert min(weights) >= SWITCHED_OFF.featured_floor / len(GAMES)
    ranked("stream_games", ["comet_courier", "drumfort", "sumspire"], NOW)
    hours = [NOW + timedelta(hours=hour) for hour in range(300)]
    chosen = Counter(featured(switched_on(), STREAM_GAMES, GAMES, period_of(at), at).featured for at in hours)
    assert set(chosen) == set(GAMES)


def test_one_pick_in_five_is_serendipity_as_the_owner_decided() -> None:
    weights = turn_weights(GAMES, {GAMES[0]: 1.0}, ENGAGEMENT.featured_floor)
    assert sum(weights[1:]) == pytest.approx(0.2 * (len(GAMES) - 1) / len(GAMES))


def test_a_featured_pick_says_whether_it_is_serendipity() -> None:
    ranked(STREAM_GAMES, [GAMES[0]], NOW)
    picks = [featured(switched_on(), STREAM_GAMES, GAMES, f"turn@{turn}", NOW) for turn in range(2000)]
    adaptive = [pick for pick in picks if pick.mode is Mode.ADAPTIVE]
    serendipity = [pick for pick in adaptive if pick.serendipity]
    assert 0.16 < len(serendipity) / len(adaptive) < 0.24
    assert all(pick.featured == GAMES[0] for pick in adaptive if not pick.serendipity)
    assert set(pick.featured for pick in serendipity) == set(GAMES)
    assert not featured(SWITCHED_OFF, STREAM_GAMES, GAMES, "turn@1", NOW).serendipity


def test_the_twitch_channel_mostly_shows_the_leading_arm_and_still_tries_every_arm() -> None:
    arms = list(CHANNEL_ARMS)
    leader = arms[5]
    rows = [
        {
            "surface": TWITCH_CHANNEL,
            "item": arm,
            "sampled_rank": rank,
            "share": 0.9 if arm == leader else 0.01,
            "computed_at": NOW,
        }
        for rank, arm in enumerate(arms, start=1)
    ]
    written(CONTENT_RANKING, rows)
    picks = [featured(switched_on(), TWITCH_CHANNEL, arms, f"drumfort@{turn}", NOW) for turn in range(2000)]
    chosen = Counter(pick.featured for pick in picks)
    assert chosen.most_common(1)[0][0] == leader
    assert set(chosen) == set(arms)
    assert 0.08 < sum(pick.mode is Mode.HOLDOUT for pick in picks) / len(picks) < 0.16
    assert featured(switched_on(), TWITCH_CHANNEL, arms, "drumfort@1", NOW) == picks[1]
    assert featured(SWITCHED_OFF, TWITCH_CHANNEL, arms, "drumfort@1", NOW).featured == "retro_hunt"


def test_stream_blocks_alternate_their_variants() -> None:
    variants = ("facts", "challenge")
    start = switchback_block(NOW, minutes=BLOCK_MINUTES)
    blocks = [start.model_copy(update={"index": start.index + offset}) for offset in range(-(start.index % 2), 40)]
    picked = [switchback_variant(experiment="title_style", variants=variants, block=block) for block in blocks]
    assert all(set(picked[index : index + 2]) == set(variants) for index in range(0, len(picked) - 1, 2))
    assert switchback_block(NOW, minutes=30).end == datetime(2026, 11, 16, 20, 30, tzinfo=UTC)


def lake_winner(winner: str) -> None:
    written(
        ENGAGEMENT_EXPERIMENTS,
        [{"experiment": "cta_copy", "metric": "click_rate", "primary": True, "winner": winner}],
    )


def shipped_lines() -> list[str]:
    told: list[str] = []

    async def tell(text: str) -> None:
        told.append(text)

    asyncio.run(ship_winners(tell))
    return told


def test_visits_split_evenly_and_a_shipped_winner_stays_after_the_lake_forgets_it() -> None:
    split = Counter(
        hashed_variant(experiment="cta_copy", variants=("watch_live", "beat_the_ai"), unit=visit) for visit in VISITS
    )
    assert 0.47 < split["beat_the_ai"] / len(VISITS) < 0.53
    planned(dict.fromkeys(SITE_TESTS + STREAM_TESTS, "decided"))
    lake_winner("beat_the_ai")

    [line] = shipped_lines()
    assert shipped_lines() == []
    written(
        ENGAGEMENT_EXPERIMENTS, [{"experiment": "cta_copy", "metric": "click_rate", "primary": True, "winner": None}]
    )
    planned({"cta_copy": "running"})

    assert line == "🧪 The main button now says 'Beat me': more people clicked it."
    assert {visit_variants(switched_on(), visit).shipped["cta_copy"] for visit in VISITS[:50]} == {"beat_the_ai"}


def test_a_shipped_site_winner_is_shown_but_no_longer_reported_as_tested() -> None:
    planned({"cta_copy": "running", "hero_text": "running"})
    with Session(engine) as session:
        session.add(ExperimentWinner(experiment="cta_copy", winner="beat_the_ai"))
        session.commit()

    answer = visit_variants(switched_on(), VISITS[0])

    assert set(answer.variants) == {"hero_text"}
    assert answer.shipped == {"cta_copy": "beat_the_ai"}


def test_a_shipped_stream_winner_is_shown_but_no_longer_reported_as_tested() -> None:
    planned(dict.fromkeys(STREAM_TESTS, "running"))
    with Session(engine) as session:
        session.add(ExperimentWinner(experiment="commentary_style", winner="current"))
        session.commit()

    answer = stream_variants(switched_on(), NOW)

    assert set(answer.variants) == set(STREAM_TESTS) - {"commentary_style"}
    assert answer.shipped == {"commentary_style": "current"}
    assert stream_variant(switched_on(), "commentary_style", NOW) == "current"


def test_the_lake_reads_every_shipped_winner_so_its_plan_moves_on() -> None:
    with Session(engine) as session:
        session.add_all(
            [
                ExperimentWinner(experiment="commentary_style", winner="current"),
                ExperimentWinner(experiment="cta_copy", winner="beat_the_ai"),
            ]
        )
        session.commit()

    assert client.get("/engagement/variants/shipped").json() == {
        "commentary_style": "current",
        "cta_copy": "beat_the_ai",
    }


def test_a_music_round_splits_its_takes_and_then_serves_everyone_the_winner_the_lake_names() -> None:
    planned(dict.fromkeys(SITE_TESTS + STREAM_TESTS, "running"))
    split = Counter(visit_variants(switched_on(), visit).variants[MUSIC_ROUND] for visit in VISITS)
    assert 0.47 < split["express_lane"] / len(VISITS) < 0.53
    written(
        ENGAGEMENT_EXPERIMENTS,
        [{"experiment": MUSIC_ROUND, "metric": "kept_rate", "primary": True, "winner": "express_lane"}],
    )
    shipped_lines()
    assert {visit_variants(switched_on(), visit).shipped[MUSIC_ROUND] for visit in VISITS} == {"express_lane"}


def test_a_winner_rolls_back_when_the_lake_turns_and_the_pause_holds_shipping() -> None:
    lake_winner("beat_the_ai")
    shipped_lines()
    lake_winner("watch_live")
    with Session(engine) as session:
        session.get_one(AutonomySwitch, SWITCH_ID).paused = True
        session.commit()
    assert shipped_lines() == []
    with Session(engine) as session:
        session.get_one(AutonomySwitch, SWITCH_ID).paused = False
        session.commit()

    assert shipped_lines() == ["🧪 The main button now says 'Watch me live' again: it does better than 'Beat me' now."]


def test_only_planned_experiments_run_and_an_unplanned_one_is_not_served() -> None:
    assert visit_variants(switched_on(), VISITS[0]).variants == {}
    planned(
        {"cta_copy": "running", "hero_text": "queued", "win_dialog": "queued", MUSIC_ROUND: "queued"}
        | dict.fromkeys(STREAM_TESTS, "running")
    )
    assert set(visit_variants(switched_on(), VISITS[0]).variants) == {"cta_copy"}
    assert set(stream_variants(switched_on(), NOW).variants) == set(STREAM_TESTS)
    planned({"hero_text": "running"})
    assert set(visit_variants(switched_on(), VISITS[0]).variants) == {"hero_text"}
    plan = client.get("/lakehouse/engagement").json()["plan"]
    assert [(row["experiment"], row["metric"]) for row in plan] == [("hero_text", "click_rate")]


def test_promotion_drafts_the_most_engaging_kind_first() -> None:
    ranked("promotion", [WEEKLY, RECORD, LAB], NOW)
    events = [promotion_event(LAB), promotion_event(RECORD), promotion_event(WEEKLY)]
    served = [item.item for item in ranking(switched_on(), "promotion", "2026-11-16T20:00:00+00:00", NOW).items]
    assert [event.kind for event in draft_order(switched_on(), events, NOW)] == served


def test_the_data_platform_shows_experiments_with_enough_data_and_holdouts_still_gathering() -> None:
    row: dict[str, object] = {
        "experiment": "holdout_home_games",
        "kind": "holdout",
        "metric": "click_rate",
        "control": "holdout",
        "treatment": "adaptive",
        "control_n": 1200,
        "treatment_n": 8800,
        "control_estimate": 0.05,
        "treatment_estimate": 0.06,
        "effect": 0.01,
        "ci_lower": -0.004,
        "ci_upper": 0.024,
        "confidence": 0.95,
        "holm_p": 0.21,
        "srm_ok": True,
        "verdict": "no clear change",
        "enough": True,
        "primary": True,
        "winner": None,
        "computed_at": NOW,
    }
    thin = {**row, "experiment": "cta_copy", "kind": "ab", "enough": False}
    gathering = {**row, "experiment": "holdout_twitch_channel", "enough": False, "verdict": "not enough data yet"}
    gathering.update(dict.fromkeys(("control_estimate", "treatment_estimate", "effect", "ci_lower", "ci_upper"), None))
    written(ENGAGEMENT_EXPERIMENTS, [row, thin, gathering])
    answer = client.get("/lakehouse/engagement").json()
    assert not any(answer["switches"].values())
    shown = {experiment["experiment"]: experiment for experiment in answer["experiments"]}
    assert list(shown) == ["holdout_home_games", "holdout_twitch_channel"]
    assert (shown["holdout_twitch_channel"]["verdict"], shown["holdout_twitch_channel"]["effect"]) == (
        "gathering data",
        None,
    )


def unreadable(error: OSError) -> Callable[[], dict[str, str]]:
    def winners() -> dict[str, str]:
        raise error

    return winners


def test_a_lake_gateway_error_or_timeout_is_a_warning_and_a_refused_lake_read_an_error(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    gateway = OSError(
        "Kernel error -> Generic S3 error: Error performing GET https://lake.example.com/gold/engagement_experiments/"
        "_delta_log/_last_checkpoint, after 10 retries - Server returned non-2xx status code: 502 Bad Gateway"
    )
    timeout = LakeUnavailable(
        "The lake cannot read gold.engagement_experiments: Generic S3 error: Error performing GET "
        "https://lake.example.com/gold/engagement_experiments/_delta_log/_last_checkpoint in 180.2s, after 10 "
        "retries, max_retries: 10, retry_timeout: 180s - HTTP error: error sending request: operation timed out"
    )
    refused = OSError("Generic S3 error: Server returned non-2xx status code: 403 Forbidden")
    levels = []
    sink = logger.add(lambda message: levels.append(message.record["level"].name), level="WARNING")
    try:
        for error in (gateway, timeout, refused):
            monkeypatch.setattr(shipped, "winners", unreadable(error))
            assert shipped_lines() == []
    finally:
        logger.remove(sink)

    assert levels == ["WARNING", "WARNING", "ERROR"]
