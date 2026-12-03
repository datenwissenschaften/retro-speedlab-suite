import os
import subprocess
from concurrent.futures import Future
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import pytest

from retrospeedlab.maintainer import plans
from retrospeedlab.maintainer.discord import Channel
from retrospeedlab.maintainer.followups import Outcome
from retrospeedlab.maintainer.github import PULL_CLOSED, PULL_MERGED, PullState
from retrospeedlab.maintainer.inbox import Inbox
from retrospeedlab.maintainer.interface.components import note
from retrospeedlab.maintainer.limits import CLAUDE, UsageLimit
from retrospeedlab.maintainer.plans import (
    FINISHED,
    FIRST,
    PAUSED,
    RESUMED,
    SPLIT,
    STOPPED,
    Plans,
    chosen,
    open_steps,
    read_plans,
)
from retrospeedlab.maintainer.repos import SUITE, Repo
from retrospeedlab.maintainer.sessions import Sessions
from retrospeedlab.maintainer.settings import LabWindows
from retrospeedlab.maintainer.state import Request, load_state
from tests.maintainer.test_inbox import CHANNEL, MESSAGES, OWNER, FakeDiscord, posted, started

SUITE_PLAN = """# retro-speedlab-suite: implementation plan

## Decisions (owner)
1. **History:** one squashed commit.

## Owner
1. **Go signal** for the GitHub repo.

## Open work, in order
1. (owner) **Old folders into `_bak`:** move them. Next action: at the end of the session.
2. **Media pipeline:** needs librosa.
   Next action: add a `media` extra.
3. **Phase 3 leftovers:**
   - **Typed backend:** pyright excludes the backend.
4. (owner) **Phases 5–7, only after the owner's go:**
   - Cutover.

## Risks
- **One lock** over CUDA torch.
"""
DESIGN_PLAN = """# Music A/B tests: development plan

## Decisions (owner, 2026-12-01)
- Two takes per game.

## Design

### Mute
The engine mutes.

## Open
- Two minutes is a first guess.
"""
OWNER_PLAN = "# Owner only\n\n## Steps\n- (owner) Flip the DNS record.\n"
PULL = "https://github.com/datenwissenschaften/retro-speedlab-suite/pull/9"
OPEN_PULL = {"number": 9, "html_url": PULL, "head": {"sha": "abc123", "ref": "maintainer/2026-12-02T1000"}}
RED = {"name": "CI", "conclusion": "failure", "html_url": "https://github.com/x/runs/1"}
GREEN = {"name": "CI", "conclusion": "success", "html_url": "https://github.com/x/runs/2"}
DONE = Outcome(pull_requests=(PULL,), dropped=(), summary="Done.")
NOTHING = Outcome(pull_requests=(), dropped=(), summary="Nothing changed. The step needs data.")


class FakeGithub:
    def __init__(self, monkeypatch: pytest.MonkeyPatch) -> None:
        self.pulls: list[dict[str, Any]] = []
        self.runs: list[dict[str, Any]] = [GREEN]
        self.state = PULL_MERGED
        self.files: set[str] = set()
        self.closed: list[int] = []
        self.deleted: list[str] = []
        for name in (
            "own_pulls",
            "workflow_runs",
            "pull_state",
            "close_pull",
            "delete_branch",
            "failure_logs",
            "file_at",
        ):
            monkeypatch.setattr(plans, name, getattr(self, name))

    def own_pulls(self, token: str, repository: str) -> list[dict[str, Any]]:
        return self.pulls

    def workflow_runs(self, token: str, repository: str, sha: str) -> list[dict[str, Any]]:
        return self.runs

    def close_pull(self, token: str, repository: str, number: int) -> None:
        self.closed.append(number)

    def delete_branch(self, token: str, repository: str, branch: str) -> None:
        self.deleted.append(branch)

    def failure_logs(self, token: str, repository: str, runs: list[dict[str, Any]]) -> str:
        return "E   assert 1 == 2"

    def file_at(self, token: str, repository: str, path: str, ref: str) -> str | None:
        return "x" if path in self.files else None

    def pull_state(self, token: str, repository: str, number: str) -> PullState:
        assert (repository, number) == (SUITE, "9")
        return "feat: step", self.state, None


class Runner:
    def __init__(self, tmp_path: Path, texts: dict[str, str], outcome: Outcome | None) -> None:
        self.inbox = Inbox(Channel("token", CHANNEL), OWNER, tmp_path, lambda text: self.plans.command(text))
        self.inbox.state.after = "100"
        self.texts = texts
        self.requests: list[str] = []
        self.outcome = outcome
        self.sessions = Sessions(self.inbox, self.request, lambda: self.plans.busy(), lambda thread: None)
        lab = LabWindows(starts=((datetime.now(UTC) - timedelta(hours=2)).time(),), minutes=45)
        self.held = False
        self.plans = Plans(self.sessions, lab, "token", lambda: self.texts, self.start, lambda: self.held)

    def request(self, request: Request) -> Outcome | None:
        return None

    def start(self, request: str) -> Outcome | None:
        self.requests.append(request)
        if self.outcome is None:
            raise UsageLimit(CLAUDE, datetime(2099, 1, 1, tzinfo=UTC))
        return self.outcome

    def poll(self) -> None:
        self.plans.due = datetime.now(UTC)
        self.plans.poll()
        if self.plans.running is not None:
            self.plans.running.exception()
            self.plans.poll()


def sent(text: str) -> tuple[str, str, Any]:
    return ("POST", MESSAGES, {**note(text), "allowed_mentions": {"parse": []}})


def test_the_open_steps_skip_owner_items_and_every_other_section() -> None:
    steps = open_steps(SUITE_PLAN)

    assert steps == [
        "2. **Media pipeline:** needs librosa.\n   Next action: add a `media` extra.",
        "3. **Phase 3 leftovers:**\n   - **Typed backend:** pyright excludes the backend.",
    ]


def test_a_plan_with_a_design_and_no_steps_is_split_first() -> None:
    assert open_steps(DESIGN_PLAN) == [SPLIT]


def test_a_plan_with_only_owner_steps_or_no_design_has_nothing_open() -> None:
    assert open_steps(OWNER_PLAN) == []
    assert open_steps("# Notes\n\n## Open\n- A question.\n") == []


def test_the_plan_in_work_goes_on_before_an_older_one_and_the_owners_choice_before_both(tmp_path: Path) -> None:
    work = load_state(tmp_path / "missing.json").plans
    texts = {"suite": SUITE_PLAN, "music-ab": DESIGN_PLAN, "owner": OWNER_PLAN}

    assert chosen(texts, work) == ("suite", open_steps(SUITE_PLAN)[0])
    work.plan = "music-ab"
    assert chosen(texts, work) == ("music-ab", SPLIT)
    work.first = "suite"
    assert chosen(texts, work) == ("suite", open_steps(SUITE_PLAN)[0])
    work.stopped = ["suite"]
    assert chosen(texts, work) == ("music-ab", SPLIT)


def test_the_plans_are_read_from_main_oldest_first(tmp_path: Path) -> None:
    origin = tmp_path / "origin"
    (origin / "docs").mkdir(parents=True)
    git(origin, "init", "--quiet", "--initial-branch=main")
    for name, day in (("zeta", "2026-11-01"), ("alpha", "2026-12-01")):
        (origin / "docs" / f"{name}-implementation-plan.md").write_text(f"# {name}\n", encoding="utf-8")
        git(origin, "add", ".")
        git(origin, "commit", "--quiet", "-m", f"docs: {name}", "--date", f"{day}T10:00:00", day=day)
    (origin / "docs" / "operations.md").write_text("# Ops\n", encoding="utf-8")

    found = read_plans(Repo(SUITE, tmp_path / "work", origin, ()))

    assert list(found.items()) == [("zeta", "# zeta\n"), ("alpha", "# alpha\n")]


def git(path: Path, *arguments: str, day: str = "2026-11-01") -> None:
    identity = ["-c", "user.name=maintainer", "-c", "user.email=maintainer@example.com"]
    environment = {**os.environ, "GIT_COMMITTER_DATE": f"{day}T10:00:00"}
    subprocess.run(["git", *identity, *arguments], cwd=path, check=True, capture_output=True, env=environment)


def test_an_idle_maintainer_works_the_next_step_and_waits_for_its_pull_request(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    FakeDiscord(monkeypatch, [])
    github = FakeGithub(monkeypatch)
    runner = Runner(tmp_path, {"suite": SUITE_PLAN}, DONE)
    runner.poll()

    [request] = runner.requests
    assert "docs/suite-implementation-plan.md" in request
    assert open_steps(SUITE_PLAN)[0] in request
    assert "(owner)" in request
    assert load_state(runner.inbox.path).plans.pull == PULL

    github.pulls = [OPEN_PULL]
    runner.poll()
    assert len(runner.requests) == 1

    github.pulls = []
    runner.poll()
    assert len(runner.requests) == 2
    assert runner.plans.work.failures == 0


def test_owner_requests_bugsink_issues_lab_windows_and_pauses_go_first(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    FakeDiscord(monkeypatch, [])
    FakeGithub(monkeypatch)
    runner = Runner(tmp_path, {"suite": SUITE_PLAN}, DONE)
    runner.inbox.state.pending = [Request("owner", "101", "101", "Fix it")]
    runner.poll()
    runner.inbox.state.pending = []
    runner.plans.work.paused = True
    runner.poll()
    runner.plans.work.paused = False
    runner.plans.lab = LabWindows(starts=(datetime.now(UTC).time(),), minutes=45)
    runner.poll()
    runner.plans.lab = LabWindows(starts=((datetime.now(UTC) - timedelta(hours=2)).time(),), minutes=45)
    runner.sessions.paused_until = datetime.now(UTC) + timedelta(hours=1)
    runner.poll()
    runner.sessions.paused_until = datetime.now(UTC)
    runner.held = True
    runner.poll()

    assert runner.requests == []


def test_an_owner_request_waits_while_a_plan_session_runs(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    FakeDiscord(monkeypatch, [])
    runner = Runner(tmp_path, {}, DONE)
    runner.plans.running = Future()
    runner.inbox.state.pending = [Request("owner", "101", "101", "Fix it")]
    runner.sessions.step()

    assert runner.sessions.running is None


def test_a_usage_limit_pauses_every_session(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    FakeDiscord(monkeypatch, [])
    FakeGithub(monkeypatch)
    runner = Runner(tmp_path, {"suite": SUITE_PLAN}, None)
    runner.poll()

    assert runner.sessions.paused() == datetime(2099, 1, 1, tzinfo=UTC)
    assert runner.plans.work.failures == 0


def test_a_step_that_fails_twice_pauses_its_plan_in_a_thread_and_the_next_plan_goes_on(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    fake = FakeDiscord(monkeypatch, [])
    FakeGithub(monkeypatch)
    runner = Runner(tmp_path, {"suite": SUITE_PLAN, "music-ab": DESIGN_PLAN}, NOTHING)
    runner.poll()
    assert fake.written() == []
    runner.poll()

    assert "The last run of this work ended with: Nothing changed" in runner.requests[1]
    text = STOPPED.format(
        name="suite", path="docs/suite-implementation-plan.md", step=open_steps(SUITE_PLAN)[0], reason="Nothing changed"
    )
    assert fake.written() == [sent(text), started("300", text.splitlines()[0])]
    assert load_state(runner.inbox.path).plans.stopped == ["suite"]

    runner.poll()
    assert SPLIT in runner.requests[2]


def test_a_red_plan_pull_request_is_closed_and_its_logs_go_to_the_next_session(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    FakeDiscord(monkeypatch, [])
    github = FakeGithub(monkeypatch)
    runner = Runner(tmp_path, {"suite": SUITE_PLAN}, DONE)
    runner.poll()
    github.pulls, github.runs = [OPEN_PULL], [RED]
    runner.poll()

    assert (github.closed, github.deleted) == ([9], ["maintainer/2026-12-02T1000"])
    assert "failed CI: CI https://github.com/x/runs/1" in runner.requests[1]
    assert "E   assert 1 == 2" in runner.requests[1]
    assert runner.plans.work.failures == 1


def test_a_plan_pull_request_closed_without_a_merge_counts_as_a_failure(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    FakeDiscord(monkeypatch, [])
    github = FakeGithub(monkeypatch)
    runner = Runner(tmp_path, {"suite": SUITE_PLAN}, DONE)
    runner.poll()
    github.state = PULL_CLOSED
    runner.poll()

    assert runner.plans.work.failures == 1
    assert "closed without a merge" in runner.requests[1]


def test_a_deleted_plan_is_announced_as_finished_once(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    fake = FakeDiscord(monkeypatch, [])
    FakeGithub(monkeypatch)
    runner = Runner(tmp_path, {"suite": SUITE_PLAN}, DONE)
    runner.poll()
    runner.texts = {}
    runner.poll()
    runner.poll()

    assert fake.written() == [sent(FINISHED.format(name="suite"))]
    assert runner.plans.work.plan is None


@pytest.mark.parametrize(
    ("said", "answer", "paused"),
    [("Pause plans", PAUSED, True), ("resume plans", RESUMED, False)],
)
def test_the_owner_pauses_and_resumes_plans_from_the_channel(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, said: str, answer: str, paused: bool
) -> None:
    fake = FakeDiscord(monkeypatch, [posted("101", OWNER, said)])
    FakeGithub(monkeypatch)
    runner = Runner(tmp_path, {}, DONE)
    runner.inbox.poll()

    assert runner.inbox.state.pending == []
    assert load_state(runner.inbox.path).plans.paused is paused
    [(_, _, body)] = fake.written()
    assert body["message_reference"]["message_id"] == "101"
    assert answer in str(body)


def test_work_on_a_plan_moves_it_first_and_lifts_its_pause(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    fake = FakeDiscord(monkeypatch, [posted("101", OWNER, "work on music-ab"), posted("102", OWNER, "work on the HUD")])
    github = FakeGithub(monkeypatch)
    github.files = {"docs/music-ab-implementation-plan.md"}
    runner = Runner(tmp_path, {"suite": SUITE_PLAN, "music-ab": DESIGN_PLAN}, DONE)
    runner.plans.work.stopped = ["music-ab"]
    runner.inbox.poll()

    assert [request.text for request in runner.inbox.state.pending] == ["work on the HUD"]
    assert (runner.plans.work.first, runner.plans.work.stopped) == ("music-ab", [])
    assert FIRST.format(name="music-ab") in str(fake.written()[0])
