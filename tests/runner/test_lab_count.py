import json
from pathlib import Path

from retrospeedlab.runner.lab.run import count_lab_run

SESSION = "41a9e4eb-3ad6-4203-a0f4-222e52f48839"


def answer(text: str, model: str) -> dict[str, object]:
    content = [{"type": "text", "text": text}]
    message: dict[str, object] = {"id": "m1", "model": model, "role": "assistant", "usage": {}, "content": content}
    return {
        "type": "assistant",
        "message": message,
        "parent_tool_use_id": None,
        "session_id": SESSION,
        "timestamp": "2026-11-23T07:35:23.684Z",
    }


def result(cost: float, failed: bool) -> dict[str, object]:
    return {"type": "result", "session_id": SESSION, "total_cost_usd": cost, "is_error": failed, "num_turns": 1}


def lab_log(folder: Path, events: list[dict[str, object]]) -> Path:
    log = folder / "2026-11-23T0735.jsonl"
    log.write_text("\n".join(json.dumps(event) for event in [{"type": "system", "subtype": "init"}, *events]))
    return log


def test_a_lab_session_stopped_by_the_usage_limit_leaves_the_game_due_for_a_lab_run(tmp_path: Path) -> None:
    limited = answer("You've hit your weekly limit · resets 3am (UTC)", "<synthetic>")
    log = lab_log(tmp_path, [{"type": "rate_limit_event"}, limited, result(0, failed=True)])
    count_lab_run(tmp_path / ".agent-last-run", log)
    assert not (tmp_path / ".agent-last-run").exists()


def test_a_lab_session_without_a_log_leaves_the_game_due_for_a_lab_run(tmp_path: Path) -> None:
    count_lab_run(tmp_path / ".agent-last-run", tmp_path / "missing.jsonl")
    assert not (tmp_path / ".agent-last-run").exists()


def test_a_lab_session_that_worked_counts_as_the_games_last_lab_run(tmp_path: Path) -> None:
    log = lab_log(tmp_path, [answer("The walk is stuck at the gravel.", "claude-opus-5-5"), result(3.46, failed=False)])
    count_lab_run(tmp_path / ".agent-last-run", log)
    assert (tmp_path / ".agent-last-run").is_file()
