from pathlib import Path
from typing import IO

import pytest

from retrospeedlab.runner.lab import session
from retrospeedlab.runner.lab.session import Session, claude_round
from retrospeedlab.runner.settings import LabSettings


def test_a_lab_session_waits_for_its_subagents_and_its_checks_until_the_runner_stops_it(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    lab = LabSettings(
        model="model",
        minutes=50,
        wrap_up_minutes=5,
        check_minutes=45,
        git_name="lab",
        git_email="lab@example.com",
        checks=[],
        stagnant_hours=4,
    )
    environments: list[dict[str, str]] = []

    def run_until(
        command: list[str], environment: dict[str, str], cwd: Path, output: IO[bytes], seconds: float
    ) -> int | None:
        environments.append(environment)
        return 0

    monkeypatch.setattr(session, "run_until", run_until)

    claude_round(lab, Session(tmp_path, tmp_path, tmp_path / "lab.jsonl", {"PATH": "/bin"}), ["prompt"], 45)

    assert environments == [
        {
            "PATH": "/bin",
            "CLAUDE_CODE_PRINT_BG_WAIT_CEILING_MS": "0",
            "BASH_DEFAULT_TIMEOUT_MS": "2700000",
            "BASH_MAX_TIMEOUT_MS": "2700000",
        }
    ]
