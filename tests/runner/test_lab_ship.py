import json
import os
import subprocess
from pathlib import Path

import httpx
import pytest
import respx

from retrospeedlab.addresses import SUITE_REPOSITORY
from retrospeedlab.github import API_URL
from retrospeedlab.runner.lab import ship as lab_ship
from retrospeedlab.runner.lab.ship import FOOTER, NO_REPORT, proposed, ship
from retrospeedlab.runner.lab.workspace import GITHUB_TOKEN, git
from retrospeedlab.runner.settings import CONFIG, load_settings
from retrospeedlab.search.lab.tracing import REJECTED

GAMES_SUITE_MINUTES_IN_THE_LAB = 27
HOURS_BETWEEN_LAB_WINDOWS = 72
MINUTES_PER_HOUR = 60
LAB = {"GIT_AUTHOR_NAME": "lab", "GIT_AUTHOR_EMAIL": "lab@test", "GIT_COMMITTER_NAME": "lab"}
ENVIRONMENT = {**os.environ, **LAB, "GIT_COMMITTER_EMAIL": "lab@test"}
BRANCH = "lab/walk-2026-12-03T0135"
SUBJECT = "fix(speedrun): walk reads the exit door"
PULL_URL = f"https://github.com/{SUITE_REPOSITORY}/pull/7"
REPORT = "# The exit door\n\nThe search reads the door now.\n"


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


def test_a_lab_change_to_a_game_and_its_tests_goes_on_to_the_rebase_without_the_github_token(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    base = game_change(tmp_path)
    monkeypatch.delenv(GITHUB_TOKEN, raising=False)
    rebases: list[dict[str, str]] = []

    def rebased(clone: Path, environment: dict[str, str]) -> bool:
        rebases.append(environment)
        return False

    monkeypatch.setattr(lab_ship, "rebased", rebased)

    assert ship(load_settings(CONFIG).lab, tmp_path, base, ENVIRONMENT, [], BRANCH, tmp_path / "report.md") == (
        REJECTED,
        2,
    )
    assert rebases == [ENVIRONMENT]


def test_a_lab_commit_outside_the_games_and_their_tests_is_rejected_before_anything_runs(tmp_path: Path) -> None:
    base = game_change(tmp_path)
    committed(tmp_path, "src/retrospeedlab/runner/lab/ship.py")

    assert ship(load_settings(CONFIG).lab, tmp_path, base, ENVIRONMENT, [], BRANCH, tmp_path / "report.md") == (
        REJECTED,
        3,
    )


@pytest.fixture
def pushed_branch(monkeypatch: pytest.MonkeyPatch) -> list[tuple[str, str]]:
    pushes: list[tuple[str, str]] = []

    def pushed(clone: Path, checked: str, branch: str, token: str) -> str:
        pushes.append((branch, token))
        return SUBJECT

    monkeypatch.setattr(lab_ship, "stop_agent", lambda: None)
    monkeypatch.setattr(lab_ship, "pushed", pushed)
    monkeypatch.setenv(GITHUB_TOKEN, "github-token")
    return pushes


def pull_requests(auto_merge: httpx.Response) -> tuple[respx.Route, respx.Route]:
    pulls = respx.post(f"{API_URL}/repos/{SUITE_REPOSITORY}/pulls").mock(
        return_value=httpx.Response(201, json={"html_url": PULL_URL, "node_id": "PR_7"})
    )
    return pulls, respx.post(f"{API_URL}/graphql").mock(return_value=auto_merge)


@respx.mock
def test_the_checked_lab_branch_opens_a_pull_request_that_merges_itself_once_ci_passes(
    tmp_path: Path, pushed_branch: list[tuple[str, str]]
) -> None:
    report = tmp_path / "report.md"
    report.write_text(REPORT, encoding="utf-8")
    pulls, merge = pull_requests(httpx.Response(200, json={"data": {"enablePullRequestAutoMerge": {}}}))

    assert proposed(tmp_path, "c" * 40, BRANCH, report) == PULL_URL

    assert pushed_branch == [(BRANCH, "github-token")]
    opened = json.loads(pulls.calls.last.request.content)
    assert opened == {"title": SUBJECT, "head": BRANCH, "base": "main", "body": REPORT + FOOTER}
    assert pulls.calls.last.request.headers["Authorization"] == "Bearer github-token"
    mutation = json.loads(merge.calls.last.request.content)
    assert "enablePullRequestAutoMerge" in mutation["query"] and "SQUASH" in mutation["query"]
    assert mutation["variables"] == {"pull": "PR_7"}
    assert report.read_text(encoding="utf-8").endswith(f"Opened pull request {PULL_URL}, merges when CI passes.\n")


@respx.mock
def test_a_lab_run_without_a_report_says_so_in_its_pull_request(
    tmp_path: Path, pushed_branch: list[tuple[str, str]]
) -> None:
    pulls, _ = pull_requests(httpx.Response(200, json={"data": {"enablePullRequestAutoMerge": {}}}))

    assert proposed(tmp_path, "c" * 40, BRANCH, tmp_path / "missing.md") == PULL_URL
    assert json.loads(pulls.calls.last.request.content)["body"] == NO_REPORT + FOOTER
    assert not (tmp_path / "missing.md").exists()


@respx.mock
def test_a_pull_request_that_cannot_merge_itself_is_not_shipped(
    tmp_path: Path, pushed_branch: list[tuple[str, str]]
) -> None:
    report = tmp_path / "report.md"
    report.write_text(REPORT, encoding="utf-8")
    pull_requests(httpx.Response(200, json={"errors": [{"message": "Auto merge is not allowed"}]}))

    assert proposed(tmp_path, "c" * 40, BRANCH, report) is None
    assert report.read_text(encoding="utf-8") == REPORT


def test_the_lab_does_not_push_without_the_github_token(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, pushed_branch: list[tuple[str, str]]
) -> None:
    monkeypatch.delenv(GITHUB_TOKEN)

    with pytest.raises(RuntimeError, match=GITHUB_TOKEN):
        proposed(tmp_path, "c" * 40, BRANCH, tmp_path / "report.md")
    assert pushed_branch == []
