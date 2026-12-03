import time
from pathlib import Path

from retrospeedlab.runner.lab.choice import LAST_LAB_RUN, last_change
from retrospeedlab.search.settings import load_config
from retrospeedlab.search.speedrun.journal import JOURNAL_FILE, JournalStore
from retrospeedlab.search.speedrun.run import BACKTRACK_SEARCHES
from retrospeedlab.search.speedrun.stuck import STUCK_FILE, mark_stuck
from tests.search.fakes import write_config

RECENT_SECONDS = 60
NEVER = 0.0


def changed_recently(folder: Path) -> bool:
    return time.time() - last_change(load_config(write_config(folder))) < RECENT_SECONDS


def journal(folder: Path) -> JournalStore:
    return JournalStore(folder / "cache" / "tas" / JOURNAL_FILE)


def test_a_search_without_progress_or_lab_run_never_changed(tmp_path: Path) -> None:
    assert last_change(load_config(write_config(tmp_path))) == NEVER


def test_the_end_of_the_last_lab_run_counts_as_a_change(tmp_path: Path) -> None:
    (tmp_path / LAST_LAB_RUN).touch()

    assert changed_recently(tmp_path)


def test_a_stuck_level_is_no_change_but_pieces_stored_on_another_level_are(tmp_path: Path) -> None:
    (tmp_path / "cache" / "tas").mkdir(parents=True)
    for _ in range(3 * BACKTRACK_SEARCHES):
        mark_stuck(tmp_path / "cache" / "tas" / STUCK_FILE, "Boss")
    assert not changed_recently(tmp_path)

    journal(tmp_path).event("found", "Peak", 300)
    assert changed_recently(tmp_path)


def test_checkpoints_are_no_change_but_a_found_route_is(tmp_path: Path) -> None:
    (tmp_path / "cache" / "tas").mkdir(parents=True)
    journal(tmp_path).event("checkpoint", "Boss", 420)
    journal(tmp_path).event("stuck", "Boss", None)
    assert not changed_recently(tmp_path)

    journal(tmp_path).event("found", "Boss", 420)
    assert changed_recently(tmp_path)
