import os
import subprocess
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import IO

import pytest

from retrospeedlab.runner.lab import session, ship, workspace
from retrospeedlab.runner.lab.session import Session, claude_command, work
from retrospeedlab.runner.lab.ship import passes, pushed
from retrospeedlab.runner.lab.workspace import git
from retrospeedlab.runner.settings import LabSettings
from retrospeedlab.search.lab import agent
from retrospeedlab.search.lab.agent import as_agent
from retrospeedlab.search.lab.branch import branch_changes

LAB = LabSettings(
    model="model",
    minutes=50,
    wrap_up_minutes=5,
    check_minutes=45,
    git_name="lab",
    git_email="lab@example.com",
    checks=[],
    stagnant_hours=4,
)
SUDO = agent.AS_AGENT
AS_AGENT = ("as-agent",)
IDENTITY = {"GIT_AUTHOR_NAME": "lab", "GIT_AUTHOR_EMAIL": "lab@test", "GIT_COMMITTER_NAME": "lab"}
ENVIRONMENT = {**os.environ, **IDENTITY, "GIT_COMMITTER_EMAIL": "lab@test"}


def test_the_lab_switches_to_the_agent_user_without_a_password_and_with_a_reset_environment(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(agent, "AS_AGENT", SUDO)
    assert as_agent(["claude", "-p"]) == ["sudo", "--non-interactive", "--user=agent", "--", "claude", "-p"]


@pytest.fixture
def recorded(monkeypatch: pytest.MonkeyPatch) -> list[list[str]]:
    monkeypatch.setattr(agent, "AS_AGENT", AS_AGENT)
    commands: list[list[str]] = []

    def run(command: list[str], **options: object) -> subprocess.CompletedProcess[str]:
        commands.append(command)
        return subprocess.CompletedProcess(command, 0, "", "")

    monkeypatch.setattr(subprocess, "run", run)
    return commands


def test_the_lab_session_its_checks_and_its_git_run_as_the_agent(tmp_path: Path, recorded: list[list[str]]) -> None:
    lab_session = Session(tmp_path, tmp_path / "game", tmp_path / "lab.jsonl", {})

    assert claude_command(LAB, lab_session, ["prompt"])[:2] == ["as-agent", "claude"]
    assert passes(["uv", "run", "pytest"], tmp_path, {}, 1)
    git(tmp_path, {}, "rev-parse", "HEAD")

    assert recorded == [
        ["as-agent", "uv", "run", "pytest"],
        ["as-agent", "git", "-C", str(tmp_path), "rev-parse", "HEAD"],
    ]


def test_the_lab_clone_lives_in_the_agent_folder_and_is_cloned_by_the_agent(
    tmp_path: Path, recorded: list[list[str]]
) -> None:
    clone = workspace.checkout(LAB, tmp_path)

    assert clone == tmp_path / ".lab" / "agent" / "retro-speedlab-suite"
    assert all(command[0] == "as-agent" for command in recorded)
    assert ["as-agent", "git", "clone", "--quiet", workspace.SUITE_URL, str(clone)] in recorded


def test_every_agent_process_is_stopped_once_the_lab_session_ends(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, recorded: list[list[str]]
) -> None:
    def run_until(
        command: list[str], environment: dict[str, str], cwd: Path, output: IO[bytes], seconds: float
    ) -> int | None:
        return 0

    monkeypatch.setattr(session, "run_until", run_until)

    work(LAB, Session(tmp_path, tmp_path, tmp_path / "lab.jsonl", {}), "prompt")

    assert recorded == [["as-agent", "kill", "-KILL", "-1"]]


def commit(clone: Path, name: str) -> str:
    (clone / name).write_text(name, encoding="utf-8")
    subprocess.run(["git", "-C", str(clone), "add", name], env=ENVIRONMENT, check=True)
    subprocess.run(["git", "-C", str(clone), "commit", "--quiet", "-m", name], env=ENVIRONMENT, check=True)
    return git(clone, ENVIRONMENT, "rev-parse", "HEAD")


@pytest.fixture
def remote(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    bare = tmp_path / "remote.git"
    subprocess.run(["git", "init", "--quiet", "--bare", "--initial-branch=main", str(bare)], check=True)
    monkeypatch.setattr(workspace, "PUSH_URL", str(bare))
    monkeypatch.setattr(ship, "PUSH_URL", str(bare))

    @contextmanager
    def deploy_key() -> Iterator[dict[str, str]]:
        yield dict(os.environ)

    monkeypatch.setattr(ship, "deploy_key", deploy_key)
    return bare


def lab_clone(tmp_path: Path) -> Path:
    clone = tmp_path / "clone"
    subprocess.run(["git", "init", "--quiet", "--initial-branch=main", str(clone)], check=True)
    return clone


def test_the_runner_pushes_the_checked_commit_from_its_own_repository_and_never_runs_git_in_the_lab_clone(
    tmp_path: Path, remote: Path
) -> None:
    clone = lab_clone(tmp_path)
    checked = commit(clone, "cartridge.py")
    (clone / ".git" / "hooks" / "pre-push").write_text("#!/bin/sh\ntouch hooked\n", encoding="utf-8")
    (clone / ".git" / "hooks" / "pre-push").chmod(0o755)

    assert pushed(clone, checked)

    assert git(remote, ENVIRONMENT, "rev-parse", "main") == checked
    assert not (clone / "hooked").exists()


def test_a_lab_clone_that_moved_after_its_checks_is_not_pushed(tmp_path: Path, remote: Path) -> None:
    clone = lab_clone(tmp_path)
    checked = commit(clone, "cartridge.py")
    commit(clone, "unchecked.py")

    assert not pushed(clone, checked)
    assert subprocess.run(["git", "-C", str(remote), "rev-parse", "--verify", "main"], check=False).returncode != 0


def test_the_stream_reads_the_lab_branch_as_the_agent(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    clone = lab_clone(tmp_path)
    base = commit(clone, "README.md")
    commit(clone, "cartridge.py")
    commands: list[list[str]] = []
    run = subprocess.run

    def recording(command: list[str], **options: object) -> subprocess.CompletedProcess[str]:
        commands.append(command)
        return run(command[1:], capture_output=True, text=True, check=True)

    monkeypatch.setattr(agent, "AS_AGENT", AS_AGENT)
    monkeypatch.setattr(subprocess, "run", recording)

    changes = branch_changes(clone, base)

    assert changes is not None and changes.commits == 1
    assert all(command[:2] == ["as-agent", "git"] and "safe.directory=*" not in command for command in commands)
