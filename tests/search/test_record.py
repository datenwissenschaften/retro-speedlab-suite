from pathlib import Path

import msgspec
from pytest_bdd import given, parsers, scenarios, then, when

from retrospeedlab.search.speedrun.feed import SpeedrunFeed
from retrospeedlab.search.speedrun.movie import Segment, frames
from retrospeedlab.search.speedrun.record import RECORD_FILE, Record, StoredRecord, retired_path, stored_record
from retrospeedlab.search.speedrun.report import Course
from retrospeedlab.search.speedrun.routes import FULL_RUN, Leg, Part, Routes
from retrospeedlab.search.speedrun.run import Tas
from retrospeedlab.search.speedrun.runner import SegmentRunner, Start
from retrospeedlab.search.speedrun.screen import Cut, Screen
from retrospeedlab.search.speedrun.search_events import SearchEvents
from tests.search.fakes import (
    FAKE_GAME,
    FAKE_VERSION,
    FRAME_RATE,
    NO_EVENTS,
    FakeWrapper,
    RecordedEvents,
    SavingEmulator,
    fake_routes,
)

scenarios("features/record_ends_on_the_win.feature")

OLD_VERSION = "0.9.0"
WINNING_SCRIPT = [(3, 0), (3, 1), (3, 5), (3, 6), (3, 7), (3, 7), (3, 7), (3, 7)]
STALE = bytes([9])
INTO_BOSS = Segment("Boss", [[1, 0]] * 2, STALE, False)
FAST = [INTO_BOSS, Segment("Boss", [[1, 0]] * 2, STALE, True)]
SLOW = [INTO_BOSS, Segment("Boss", [[1, 0]] * 3, STALE, True)]
AFTER_WIN = [*SLOW, Segment("Boss", [[1, 0]] * 2, STALE, True)]
BROKEN = [Segment("Survive", [[1, 0]] * 3, STALE, False), Segment("Boss", [[1, 0]] * 2, STALE, True)]


class ShownFeed(SpeedrunFeed):
    def __init__(self, course: Course) -> None:
        self.course = course
        self.seen: list[tuple[int, str]] = []

    def show(self, segments: list[Segment], searching: str) -> None:
        self.seen.append((frames(segments), searching))


class QueuedScreen(Screen):
    def __init__(self) -> None:
        self.cuts: list[Cut] = []

    def queue(self, cut: Cut) -> None:
        self.cuts.append(cut)


class ShowingTas(Tas):
    def __init__(self, feed: SpeedrunFeed, record: Record, routes: Routes, run: Screen) -> None:
        self.feed, self.record, self.routes, self.run = feed, record, routes, run


def winning_runner(tmp_path: Path) -> SegmentRunner:
    return SegmentRunner(FakeWrapper(SavingEmulator(WINNING_SCRIPT), fake_routes(tmp_path)))


def record(tmp_path: Path) -> Record:
    return Record(tmp_path / RECORD_FILE, winning_runner(tmp_path), FAKE_VERSION, NO_EVENTS)


def stored(tmp_path: Path, version: str, segments: list[Segment]) -> None:
    (tmp_path / RECORD_FILE).write_bytes(msgspec.msgpack.encode(StoredRecord(version, segments)))


def test_a_won_run_from_power_on_becomes_the_record_and_is_restored_and_replayed_after_a_restart(tmp_path: Path):
    record(tmp_path).offer(SLOW)

    restored = record(tmp_path).segments

    assert [(piece.state, len(piece.pressed), piece.won) for piece in restored] == [
        ("Boss", 2, False),
        ("Boss", 3, True),
    ]
    assert [piece.emulator_state for piece in restored] == [bytes([2]), bytes([5])]


def test_only_a_faster_won_run_that_replays_from_power_on_replaces_the_record(tmp_path: Path):
    best = record(tmp_path)
    best.offer(SLOW)

    for slower_or_unfinished_or_broken in (SLOW, [INTO_BOSS], BROKEN):
        best.offer(slower_or_unfinished_or_broken)
        assert frames(best.segments) == frames(SLOW)
    best.offer(FAST)

    assert frames(best.segments) == frames(record(tmp_path).segments) == frames(FAST)


def test_a_new_record_and_a_won_run_that_does_not_replay_are_published(tmp_path: Path):
    events = RecordedEvents()
    best = Record(
        tmp_path / RECORD_FILE,
        winning_runner(tmp_path),
        FAKE_VERSION,
        SearchEvents(events, "walk", "1.0.0", FRAME_RATE),
    )

    best.offer(BROKEN)
    best.offer(SLOW)
    best.offer(FAST)

    published = [(topic, payload.get("kind"), payload.get("previous_frames")) for topic, _, payload in events.published]
    assert events.published[0][2]["role"] is None and events.published[0][2]["worker_seconds"] is None
    assert published == [
        ("runs.steps", "unverified", None),
        ("runs.records", None, None),
        ("runs.records", None, frames(SLOW)),
    ]


def test_the_record_is_shown_until_a_faster_run_is_verified(tmp_path: Path):
    best = record(tmp_path)

    assert best.shown([INTO_BOSS]) == [INTO_BOSS]
    assert frames(best.shown(SLOW)) == frames(best.shown([INTO_BOSS])) == frames(SLOW)
    assert frames(best.shown(FAST)) == frames(FAST)


def test_a_record_of_another_game_version_is_kept_when_it_replays_identically(tmp_path: Path):
    stored(tmp_path, OLD_VERSION, FAST)

    assert frames(record(tmp_path).segments) == frames(FAST)

    kept = stored_record(tmp_path / RECORD_FILE)
    assert kept is not None and kept.version == FAKE_VERSION
    assert not retired_path(tmp_path / RECORD_FILE, OLD_VERSION).exists()


def test_a_record_that_no_longer_replays_stays_the_record_of_its_version_and_the_search_starts_fresh(tmp_path: Path):
    stored(tmp_path, OLD_VERSION, BROKEN)

    assert record(tmp_path).segments == []

    retired = stored_record(retired_path(tmp_path / RECORD_FILE, OLD_VERSION))
    assert retired is not None and retired.version == OLD_VERSION and retired.segments == BROKEN
    assert stored_record(tmp_path / RECORD_FILE) is None


def test_the_feed_reports_the_record_while_the_search_works_on_a_level(tmp_path: Path):
    best = record(tmp_path)
    best.offer(SLOW)
    part = Part("Survive", "Survive", None)
    routes = Routes(tmp_path / "levels.msgpack", tmp_path / "progress.msgpack", [part], FAKE_VERSION)
    feed = ShownFeed(Course({}, "Survive", FRAME_RATE, {}, 1, FAKE_GAME))
    queued = QueuedScreen()
    tas = ShowingTas(feed, best, routes, queued)

    tas.show(Leg("Survive", Start("Survive", bytes([0]), None), None), [INTO_BOSS], "Boss")
    tas.show(Leg(FULL_RUN, Start("Survive", bytes([0]), None), None), FAST, "Boss")

    assert feed.seen == [(frames(SLOW), "Boss"), (frames(FAST), "Boss")]
    assert [(cut.field["part"], cut.field["frames"]) for cut in queued.cuts] == [
        (FULL_RUN, frames(SLOW)),
        (FULL_RUN, frames(FAST)),
    ]


@given("no record yet", target_fixture="folder")
def no_record(tmp_path: Path) -> Path:
    return tmp_path


@given(
    "a stored record of 5 frames to the win with a 2-frame piece after the win",
    target_fixture="folder",
)
def stored_after_win(tmp_path: Path) -> Path:
    stored(tmp_path, FAKE_VERSION, AFTER_WIN)
    return tmp_path


@when(
    "the search offers a won run of 5 frames with a 2-frame piece after the win",
    target_fixture="best",
)
def offered_after_win(folder: Path) -> Record:
    best = record(folder)
    best.offer(AFTER_WIN)
    return best


@when("the search loads the game", target_fixture="best")
def loaded(folder: Path) -> Record:
    return record(folder)


@then(parsers.parse("the record has {pieces:d} pieces in {length:d} frames"))
def record_has(best: Record, pieces: int, length: int) -> None:
    assert (len(best.segments), frames(best.segments)) == (pieces, length)


@then(parsers.parse("the saved record has {pieces:d} pieces in {length:d} frames"))
def saved_has(folder: Path, pieces: int, length: int) -> None:
    saved = stored_record(folder / RECORD_FILE)
    assert saved is not None and (len(saved.segments), frames(saved.segments)) == (pieces, length)
