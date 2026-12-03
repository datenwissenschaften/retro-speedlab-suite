from pathlib import Path

from retrospeedlab.runner.lab.run import lift_bars
from retrospeedlab.runner.lab.ship import NOTES
from retrospeedlab.search.lab.tracing import DEPLOYED, REJECTED
from retrospeedlab.search.speedrun.stuck import BARRED_FILE, bar, load_barred


def barred_walk(folder: Path) -> Path:
    bar(folder / BARRED_FILE, "Gravel Walk", "GravelWalk")
    return folder / BARRED_FILE


def test_a_shipped_lab_change_lifts_the_bars_its_old_package_set(tmp_path: Path) -> None:
    barred = barred_walk(tmp_path)
    lift_bars(DEPLOYED, tmp_path)
    assert load_barred(barred) == {}


def test_a_lab_run_that_shipped_nothing_keeps_the_bars(tmp_path: Path) -> None:
    barred = barred_walk(tmp_path)
    for outcome in [REJECTED, NOTES]:
        lift_bars(outcome, tmp_path)
    assert load_barred(barred) == {"Gravel Walk": "GravelWalk"}


def test_a_shipped_lab_change_without_bars_lifts_nothing(tmp_path: Path) -> None:
    lift_bars(DEPLOYED, tmp_path)
    assert not (tmp_path / BARRED_FILE).exists()
