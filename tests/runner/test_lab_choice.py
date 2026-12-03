from datetime import UTC, datetime
from pathlib import Path

import msgspec
import yaml

import retrospeedlab.engine
from retrospeedlab.runner.game_config import GAME_CONFIG, Slot, write_game_config
from retrospeedlab.runner.lab.choice import GameSearch, game_search, stagnant_game
from retrospeedlab.runner.settings import CONFIG, load_settings
from retrospeedlab.search.settings import load_config
from retrospeedlab.search.speedrun.journal import JOURNAL_FILE, Journal, Point
from retrospeedlab.search.speedrun.movie import Segment
from retrospeedlab.search.speedrun.paths import tas_dir
from retrospeedlab.search.speedrun.record import RECORD_FILE, StoredRecord
from retrospeedlab.search.speedrun.stuck import Stuck

DEMO = Path(retrospeedlab.engine.__file__).parent / "demo"
LINEUP = ["walk", "jump", "swim"]
NOW = 1_800_000_000.0
HOUR = 3600.0
STAGNANT_HOURS = 3
STUCK = Stuck("Boss", "2026-11-14T10:00:00+00:00", 4)


def search(slug: str, stagnant_hours: float, *, won: bool = False) -> GameSearch:
    return GameSearch(slug, stagnant_hours * HOUR, STUCK, won)


def test_the_lab_takes_the_game_with_the_most_search_hours_without_progress() -> None:
    searches = [search("recent", 3), search("longest", 7), search("progressing", 1)]
    assert stagnant_game(searches, STAGNANT_HOURS) == searches[1]


def test_the_lab_takes_an_unfinished_game_before_a_won_one_that_stagnated_longer() -> None:
    searches = [search("won", 9.6, won=True), search("unfinished", 4.3), search("fresh", 1)]
    assert stagnant_game(searches, STAGNANT_HOURS) == searches[1]


def test_the_lab_takes_a_won_game_when_no_unfinished_game_stagnated() -> None:
    searches = [search("won", 9.6, won=True), search("unfinished", 1)]
    assert stagnant_game(searches, STAGNANT_HOURS) == searches[0]


def test_no_lab_run_while_every_search_progressed_within_the_stagnant_hours() -> None:
    assert stagnant_game([search("fresh", 2.9), search("new", 0)], STAGNANT_HOURS) is None


def walk_config(folder: Path) -> Path:
    document = yaml.safe_load(CONFIG.read_text(encoding="utf-8"))
    document["collection"], document["working"] = str(DEMO), str(folder / "working")
    path = folder / "config.yaml"
    path.write_text(yaml.safe_dump(document), encoding="utf-8")
    settings = load_settings(path)
    return write_game_config(settings, "walk", Slot(featured=False, policy=False), {}, None, GAME_CONFIG)


def walk_search(folder: Path, journal: Journal | None) -> GameSearch:
    config = walk_config(folder)
    if journal is not None:
        path = tas_dir(load_config(config)) / JOURNAL_FILE
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(msgspec.json.encode(journal))
    return game_search(load_settings(folder / "config.yaml"), LINEUP, config, NOW)


def test_a_game_never_searched_on_its_version_is_not_stagnant(tmp_path: Path) -> None:
    assert walk_search(tmp_path, None).stagnant_seconds == 0.0


def test_a_search_without_any_progress_counts_its_hours_from_its_first_search(tmp_path: Path) -> None:
    started = datetime.fromtimestamp(NOW - 4 * HOUR, UTC).isoformat()
    journal = Journal([], [Point(started, 0.0)], [], {}, {}, None, {}, [])
    assert walk_search(tmp_path, journal).stagnant_seconds == 4 * HOUR


def test_a_game_without_a_record_is_not_won(tmp_path: Path) -> None:
    assert not walk_search(tmp_path, None).won


def test_a_game_with_a_record_is_won(tmp_path: Path) -> None:
    path = tas_dir(load_config(walk_config(tmp_path))) / RECORD_FILE
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(msgspec.msgpack.encode(StoredRecord("1.0.0", [Segment("Goal", [[0]], b"", won=True)])))
    assert walk_search(tmp_path, None).won
