import asyncio
import gzip
import json
from dataclasses import replace
from datetime import UTC, datetime
from pathlib import Path

import pytest

from retrospeedlab.backend.highscores.model import Highscore
from retrospeedlab.backend.lab_runs.model import LabRun
from retrospeedlab.backend.live.speedrun import Speedrun
from retrospeedlab.backend.live.store import SNAPSHOT, LiveStore
from retrospeedlab.backend.narration.line import Refusal
from retrospeedlab.backend.recap import poster
from retrospeedlab.backend.recap.learner import BULLETS, EMOJI, PLAIN, STORY, Variant
from retrospeedlab.backend.recap.poster import next_recap, reported_run
from retrospeedlab.backend.recap.sections import Day, Section, chat_line, day_sections, facts_of, nothing_new
from retrospeedlab.backend.recap.text import recap_check, template, title

from .moments import IDLE, speedrun_metadata

SINCE = datetime(2026, 11, 4, 20, 0, tzinfo=UTC)
MILESTONES = [
    {"at": "2026-11-04T10:00:00+00:00", "kind": "level", "text": "Level 1 beaten in 1:02.3"},
    {"at": "2026-11-05T09:00:00+00:00", "kind": "level", "text": "Level 2 beaten in 1:30.0"},
    {"at": "2026-11-05T11:00:00+00:00", "kind": "best", "text": "Level 1 in 1:01.0, 1.3 s faster"},
    {"at": "2026-11-05T12:00:00+00:00", "kind": "closer", "text": "Tower 2: 145 frames before the goal (was 160)"},
]
YESTERDAY = {"at": "2026-11-04T18:00:00+00:00", "seconds": 100.0}
TODAY = {"at": "2026-11-05T09:00:00+00:00", "seconds": 96.8}
GAME_PAGE = "https://games.retrospeedlab.com/pixel-pilgrim/"
PROGRESS = "https://www.retrospeedlab.com/progress"


def speedrun(history: list[dict], won: bool) -> Speedrun:
    reported = speedrun_metadata(4, 96.8, None, IDLE)["speedrun"]
    return Speedrun.model_validate({**reported, "history": history, "won": won})


def human(frames: int, at: datetime) -> Highscore:
    return Highscore(game="pixel-pilgrim", version="1.0.0", discord_id="1", name="Ada", frames=frames, set_at=at)


def quiet_day(won: bool, best_human: Highscore | None) -> Day:
    return Day(speedrun([YESTERDAY], won), [], [], [], best_human, SINCE)


BUSY_DAY = Day(
    speedrun([YESTERDAY, TODAY], True),
    MILESTONES,
    [
        LabRun(stamp="2026-11-04T1000", outcome="deployed"),
        LabRun(stamp="2026-11-05T0100", outcome="deployed"),
        LabRun(stamp="2026-11-05T0300", outcome="notes"),
    ],
    [human(6800, datetime(2026, 11, 5, 8, 0, tzinfo=UTC)), human(6720, datetime(2026, 11, 5, 9, 0, tzinfo=UTC))],
    human(6720, datetime(2026, 11, 5, 9, 0, tzinfo=UTC)),
    SINCE,
)


def test_a_busy_day_gives_one_section_per_kind_of_news_with_numbers_and_links() -> None:
    sections = day_sections(BUSY_DAY)

    assert [(section.kind, section.line, section.link) for section in sections] == [
        ("level", "Pixel Pilgrim: Level 2 beaten in 1:30.0", PROGRESS),
        ("best", "Pixel Pilgrim: new best, Level 1 in 1:01.0, 1.3 s faster", PROGRESS),
        ("run", "Pixel Pilgrim: the proven run got 3.20 s faster than yesterday", PROGRESS),
        ("closer", "Pixel Pilgrim, closest yet: Tower 2: 145 frames before the goal (was 160)", PROGRESS),
        ("lab", "2 lab runs on Pixel Pilgrim, 1 change shipped", PROGRESS),
        ("humans", "2 new human bests, the latest on Pixel Pilgrim in 1:52.00", GAME_PAGE),
        ("rivalry", "Pixel Pilgrim: the best human run is 1:52.00, 15.20 s behind the AI", GAME_PAGE),
    ]


def test_several_levels_on_one_day_are_counted_with_the_latest_named() -> None:
    two = [{**MILESTONES[1], "text": "Level 3 beaten in 2:00.0"}, MILESTONES[1]]
    sections = day_sections(replace(BUSY_DAY, milestones=two))

    assert sections[0].line == "Pixel Pilgrim: 2 new levels, the latest: Level 2 beaten in 1:30.0"


def test_a_lab_day_without_a_shipped_change_says_so() -> None:
    lab = [LabRun(stamp="2026-11-05T0300", outcome="notes")]

    sections = day_sections(replace(quiet_day(True, None), lab_runs=lab))

    assert [section.line for section in sections] == ["1 lab run on Pixel Pilgrim, nothing shipped yet"]


def test_a_quiet_day_without_humans_has_nothing_to_say() -> None:
    assert day_sections(quiet_day(True, None)) == []
    assert nothing_new([], None)


def test_a_quiet_day_shows_the_human_rivalry_until_it_repeats() -> None:
    sections = day_sections(quiet_day(True, human(5700, SINCE)))

    assert [section.line for section in sections] == [
        "Pixel Pilgrim: the best human run is 1:35.00, 1.80 s ahead of the AI"
    ]
    assert not nothing_new(sections, None)
    assert nothing_new(sections, facts_of(sections))


def test_the_rivalry_waits_until_the_ai_has_won() -> None:
    assert day_sections(quiet_day(False, human(5700, SINCE))) == []


SECTIONS = [
    Section("level", "Pixel Pilgrim: Level 2 beaten in 1:30.0", PROGRESS),
    Section("lab", "2 lab runs on Pixel Pilgrim, 1 change shipped", PROGRESS),
]
SHOWN = ("level", "lab")


def test_the_template_writes_bullets_or_one_story_line_with_or_without_emoji() -> None:
    assert template(SECTIONS, Variant(SHOWN, BULLETS, PLAIN)) == (
        "• Pixel Pilgrim: Level 2 beaten in 1:30.0\n• 2 lab runs on Pixel Pilgrim, 1 change shipped"
    )
    assert template(SECTIONS, Variant(SHOWN, BULLETS, EMOJI)) == (
        "🏆 Pixel Pilgrim: Level 2 beaten in 1:30.0\n🧪 2 lab runs on Pixel Pilgrim, 1 change shipped"
    )
    assert template(SECTIONS, Variant(SHOWN, STORY, EMOJI)) == (
        "🏆 Pixel Pilgrim: Level 2 beaten in 1:30.0. 2 lab runs on Pixel Pilgrim, 1 change shipped."
    )
    assert title(Variant(SHOWN, STORY, EMOJI)) == "📅 Today at RetroSpeedLab"
    assert title(Variant(SHOWN, STORY, PLAIN)) == "Today at RetroSpeedLab"


def test_the_chat_line_carries_the_facts_and_the_lead_link() -> None:
    assert chat_line(SECTIONS, PROGRESS) == (
        "📅 Today: Pixel Pilgrim: Level 2 beaten in 1:30.0 · 2 lab runs on Pixel Pilgrim, 1 change shipped. "
        f"More: {PROGRESS}"
    )


def test_a_model_written_recap_keeps_only_lines_the_facts_back() -> None:
    bullets = recap_check(facts_of(SECTIONS), Variant(SHOWN, BULLETS, PLAIN))

    written = bullets("- Pixel Pilgrim falls: Level 2 beaten in 1:30.0\n- The lab ran 2 times and shipped 1 change")

    assert written == "• Pixel Pilgrim falls: Level 2 beaten in 1:30.0\n• The lab ran 2 times and shipped 1 change"


@pytest.mark.parametrize(
    ("variant", "text"),
    [
        (Variant(SHOWN, BULLETS, PLAIN), "Level 2 fell in 1:29.0\nThe lab shipped 1 change"),
        (Variant(SHOWN, BULLETS, PLAIN), "Level 2 beaten in 1:30.0"),
        (Variant(SHOWN, STORY, PLAIN), "Level 2 beaten in 1:30.0 at Retro Speedlab, 1 change shipped."),
        (Variant(SHOWN, STORY, PLAIN), "🏆 Level 2 beaten in 1:30.0 and 1 change shipped."),
        (Variant(SHOWN, STORY, EMOJI), "Level 2 beaten in 1:30.0, see https://example.com"),
    ],
)
def test_a_model_written_recap_that_breaks_a_rule_is_refused(variant: Variant, text: str) -> None:
    with pytest.raises(Refusal):
        recap_check(facts_of(SECTIONS), variant)(text)


def test_the_recap_waits_twelve_hours_after_the_last_one_and_posts_at_the_chosen_hour() -> None:
    morning = datetime(2026, 11, 5, 9, 0, tzinfo=UTC)
    four = datetime(2026, 11, 5, 16, 0, tzinfo=UTC)
    yesterday = datetime(2026, 11, 4, 20, 0, tzinfo=UTC)

    assert next_recap(morning, None, 18) == datetime(2026, 11, 5, 18, 0, tzinfo=UTC)
    assert next_recap(four, None, 16) == datetime(2026, 11, 6, 16, 0, tzinfo=UTC)
    assert next_recap(four, four, 20) == datetime(2026, 11, 6, 20, 0, tzinfo=UTC)
    assert next_recap(morning, yesterday, 20) == datetime(2026, 11, 5, 20, 0, tzinfo=UTC)


def snapshot(metadata: dict) -> bytes:
    return gzip.compress(json.dumps({"metadata": metadata}).encode())


def test_the_recap_waits_until_the_search_reports_a_run(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(poster, "REPORT_WAIT_SECONDS", 0)
    store = LiveStore(tmp_path)
    store.save_document(SNAPSHOT, snapshot({}))
    run = {"milestones": MILESTONES}

    async def reported_later() -> dict:
        waiting = asyncio.create_task(reported_run(store))
        await asyncio.sleep(0)
        await asyncio.sleep(0)
        assert not waiting.done()
        store.save_document(SNAPSHOT, snapshot({"speedrun": run}))
        return await waiting

    assert asyncio.run(reported_later()) == run
