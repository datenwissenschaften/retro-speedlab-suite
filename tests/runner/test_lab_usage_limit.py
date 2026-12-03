import json
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import pytest
import yaml

import retrospeedlab.engine
from retrospeedlab.runner.lab import run, start
from retrospeedlab.runner.lab.limits import PAUSE_FILE, limited, reset, usage_limit
from retrospeedlab.runner.lab.run import LabJob, LabRequest, run_lab
from retrospeedlab.runner.lab.session import Session
from retrospeedlab.runner.lab.start import start_lab
from retrospeedlab.runner.lab.workspace import workspace
from retrospeedlab.runner.settings import CONFIG, LabSettings, RunnerSettings, load_settings

DEMO = Path(retrospeedlab.engine.__file__).parent / "demo"
HIT = datetime(2026, 11, 23, 7, 35, tzinfo=UTC)
WEEKLY = "You've hit your weekly limit · resets 3am (UTC)"
STAMP = "2026-11-23T0735"


def result(text: str, failed: bool, status: int | None, cost: float) -> dict[str, Any]:
    event: dict[str, Any] = {"type": "result", "session_id": "s", "total_cost_usd": cost, "is_error": failed}
    return {**event, "result": text, **({} if status is None else {"api_error_status": status})}


def answer(text: str, model: str) -> dict[str, Any]:
    content = [{"type": "text", "text": text}]
    message: dict[str, Any] = {"id": "m1", "model": model, "role": "assistant", "usage": {}, "content": content}
    return {"type": "assistant", "message": message, "parent_tool_use_id": None, "timestamp": "2026-11-23T07:35:23Z"}


LIMITED = [{"type": "rate_limit_event"}, answer(WEEKLY, "<synthetic>"), result(WEEKLY, True, 429, 0)]
WORKED = [answer("The walk is stuck at the gravel.", "claude-opus-5-5"), result("Done.", False, None, 3.46)]


def lab_log(folder: Path, events: list[dict[str, Any]]) -> Path:
    log = folder / f"{STAMP}.jsonl"
    log.write_text("\n".join(["not json", *(json.dumps(event) for event in events)]), encoding="utf-8")
    return log


def test_a_failed_result_on_the_weekly_limit_is_a_usage_limit_until_its_reset(tmp_path: Path) -> None:
    assert usage_limit(lab_log(tmp_path, LIMITED), HIT) == datetime(2026, 11, 24, 3, 5, tzinfo=UTC)


def test_a_session_that_worked_is_no_usage_limit(tmp_path: Path) -> None:
    assert usage_limit(lab_log(tmp_path, WORKED), HIT) is None


def test_a_limit_is_a_failed_result_with_status_429_or_a_limit_text() -> None:
    assert limited(result("API Error", True, 429, 0))
    assert limited(result("Claude AI usage limit reached", True, None, 0))
    assert limited(result("5-hour limit reached", True, None, 0))
    assert not limited(result("API Error: 500 overloaded", True, 500, 0))
    assert not limited(result("The weekly limit of the game timer", False, None, 1.0))


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("resets 3am (UTC)", datetime(2026, 11, 24, 3, 0, tzinfo=UTC)),
        ("resets 9am (UTC)", datetime(2026, 11, 23, 9, 0, tzinfo=UTC)),
        ("You've hit your 5-hour limit · resets 7:40am (UTC)", datetime(2026, 11, 23, 7, 40, tzinfo=UTC)),
        ("resets Nov 24, 3am (UTC)", datetime(2026, 11, 24, 3, 0, tzinfo=UTC)),
        ("resets Jan 2, 1am (UTC)", datetime(2027, 1, 2, 1, 0, tzinfo=UTC)),
        ("resets 2:30pm (Africa/Johannesburg)", datetime(2026, 11, 23, 12, 30, tzinfo=UTC)),
        ("Claude AI usage limit reached|1795489200", datetime(2026, 11, 24, 3, 0, tzinfo=UTC)),
        ("resets 3am (Mars/Olympus)", None),
        ("You've hit your limit", None),
    ],
)
def test_the_reset_time_is_read_from_the_limit_text(text: str, expected: datetime | None) -> None:
    assert reset(text, HIT) == expected


def test_a_limit_without_a_reset_time_pauses_the_lab_for_an_hour(tmp_path: Path) -> None:
    log = lab_log(tmp_path, [result("Claude AI usage limit reached", True, None, 0)])
    assert usage_limit(log, HIT) == HIT + timedelta(hours=1)


class Recorded:
    def __init__(self) -> None:
        self.events: list[str] = []
        self.calls: list[str] = []

    def publish(self, topic: str, key: str, payload: dict[str, Any]) -> None:
        self.events.append(str(payload["kind"]))


def runner_settings(folder: Path) -> RunnerSettings:
    document = yaml.safe_load(CONFIG.read_text(encoding="utf-8"))
    document["collection"], document["working"] = str(DEMO), str(folder)
    path = folder / "config.yaml"
    path.write_text(yaml.safe_dump(document), encoding="utf-8")
    return load_settings(path)


def lab_run(folder: Path, monkeypatch: pytest.MonkeyPatch, events: list[dict[str, Any]]) -> Recorded:
    recorded = Recorded()
    session = Session(folder, folder, folder / f"{STAMP}.jsonl", {})
    job = LabJob("walk", STAMP, folder / "game.yaml", folder / ".agent-run", session, "base", [], 0, 0, recorded)

    def prepare(settings: RunnerSettings, slug: str) -> LabJob:
        return job

    def prompt(settings: RunnerSettings, job: LabJob, request: LabRequest) -> str:
        return "prompt"

    def work(lab: LabSettings, session: Session, prompt: str) -> None:
        lab_log(folder, events)

    def ship(*arguments: object) -> tuple[str, int]:
        recorded.calls.append("ship")
        return "deployed", 1

    def record_lab_run(config: Path, log: Path, stamp: str, base: str, outcome: str, commits: int) -> None:
        recorded.calls.append(f"record {stamp} {outcome}")

    def called(name: str) -> Any:
        def call(*arguments: object) -> None:
            recorded.calls.append(name)

        return call

    for name, fake in [("prepare", prepare), ("prompt", prompt), ("work", work), ("ship", ship)]:
        monkeypatch.setattr(run, name, fake)
    monkeypatch.setattr(run, "record_lab_run", record_lab_run)
    monkeypatch.setattr(run, "best_runs_until_next_turn", called("best runs"))
    for name in ("lift_bars", "load_config", "tas_dir", "publish_every_report"):
        monkeypatch.setattr(run, name, called(name))
    return recorded


def test_a_lab_window_on_the_usage_limit_records_nothing_and_pauses_the_lab_until_the_reset(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    settings = runner_settings(tmp_path)
    workspace(settings.working).mkdir(parents=True)
    recorded = lab_run(tmp_path, monkeypatch, LIMITED)

    run_lab(settings, LabRequest("walk", "stagnant"))

    assert recorded.events == ["started"]
    assert recorded.calls == ["best runs"]
    assert not (tmp_path / ".agent-run").exists()
    assert not (tmp_path / ".agent-last-run").exists()
    pause = workspace(settings.working) / PAUSE_FILE
    assert datetime.fromisoformat(pause.read_text(encoding="utf-8")) > datetime.now(UTC)

    def no_lab_run(settings: RunnerSettings, request: LabRequest) -> None:
        raise AssertionError("a paused lab started a run")

    monkeypatch.setattr(start, "run_lab", no_lab_run)
    start_lab(settings)

    assert recorded.calls == ["best runs", "best runs"]


def test_a_lab_run_that_worked_is_judged_and_recorded_as_before(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    settings = runner_settings(tmp_path)
    workspace(settings.working).mkdir(parents=True)
    recorded = lab_run(tmp_path, monkeypatch, WORKED)

    run_lab(settings, LabRequest("walk", "stagnant"))

    assert recorded.events == ["started", "judging", "finished"]
    assert recorded.calls == [
        "ship",
        "load_config",
        "tas_dir",
        "lift_bars",
        "publish_every_report",
        f"record {STAMP} deployed",
    ]
    assert (tmp_path / ".agent-last-run").is_file()
    assert not (workspace(settings.working) / PAUSE_FILE).exists()
