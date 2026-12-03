import os
import subprocess
from pathlib import Path

import pytest

from retrospeedlab.runner.lab import ship as lab_ship
from retrospeedlab.runner.lab.ship import ship
from retrospeedlab.runner.lab.workspace import DEPLOY_KEY, git
from retrospeedlab.runner.settings import CONFIG, load_settings
from retrospeedlab.search.lab.tracing import REJECTED

GAMES_SUITE_MINUTES_IN_THE_LAB = 27
HOURS_BETWEEN_LAB_WINDOWS = 72
MINUTES_PER_HOUR = 60
LAB = {"GIT_AUTHOR_NAME": "lab", "GIT_AUTHOR_EMAIL": "lab@test", "GIT_COMMITTER_NAME": "lab"}
ENVIRONMENT = {**os.environ, **LAB, "GIT_COMMITTER_EMAIL": "lab@test"}


def test_each_lab_check_has_time_for_the_games_test_suite_as_it_runs_beside_the_search() -> None:
    assert load_settings(CONFIG).lab.check_minutes > GAMES_SUITE_MINUTES_IN_THE_LAB


def test_a_lab_run_with_every_check_at_its_limit_ends_before_the_next_lab_window() -> None:
    lab = load_settings(CONFIG).lab
    deadline = lab.minutes + lab.check_minutes * (len(lab.checks) + 1)
    assert deadline < HOURS_BETWEEN_LAB_WINDOWS * MINUTES_PER_HOUR


def committed(clone: Path, name: str) -> None:
    path = clone / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(name, encoding="utf-8")
    git(clone, ENVIRONMENT, "add", name)
    git(clone, ENVIRONMENT, "commit", "--quiet", "-m", name)


def game_change(clone: Path) -> str:
    subprocess.run(["git", "init", "--quiet", str(clone)], check=True)
    committed(clone, "README.md")
    base = git(clone, ENVIRONMENT, "rev-parse", "HEAD")
    committed(clone, "src/retrospeedlab/games/walk/cartridge.py")
    committed(clone, "tests/games/walk/test_walk.py")
    return base


def test_a_lab_change_to_a_game_and_its_tests_goes_on_to_the_rebase_without_the_push_key(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    base = game_change(tmp_path)
    monkeypatch.delenv(DEPLOY_KEY, raising=False)
    rebases: list[dict[str, str]] = []

    def rebased(clone: Path, environment: dict[str, str]) -> bool:
        rebases.append(environment)
        return False

    monkeypatch.setattr(lab_ship, "rebased", rebased)

    assert ship(load_settings(CONFIG).lab, tmp_path, base, ENVIRONMENT, []) == (REJECTED, 2)
    assert rebases == [ENVIRONMENT]


def test_a_lab_commit_outside_the_games_and_their_tests_is_rejected_before_anything_runs(tmp_path: Path) -> None:
    base = game_change(tmp_path)
    committed(tmp_path, "src/retrospeedlab/runner/lab/ship.py")

    assert ship(load_settings(CONFIG).lab, tmp_path, base, ENVIRONMENT, []) == (REJECTED, 3)
