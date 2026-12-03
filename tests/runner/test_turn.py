import sys
from pathlib import Path

from retrospeedlab.runner.turn import run_until, take_turn

SLEEPER = [sys.executable, "-c", "import time; time.sleep(60)"]


def never_loops(slug: str, exit_code: int) -> None:
    raise AssertionError(f"{slug} crash-looped with exit code {exit_code}")


def test_a_turn_stops_every_search_when_its_time_is_up() -> None:
    take_turn({"a": SLEEPER, "b": SLEEPER}, {}, 0.5, 3, never_loops)


def launches(log: Path, then: str) -> list[str]:
    return [sys.executable, "-c", f"open({str(log)!r}, 'a').write('x'); {then}"]


def test_a_search_that_keeps_stopping_restarts_alone_until_its_crash_loop_is_reported_once(tmp_path: Path) -> None:
    crasher, sleeper = tmp_path / "crasher", tmp_path / "sleeper"
    loops: list[tuple[str, int]] = []
    commands = {
        "sleeper": launches(sleeper, "import time; time.sleep(60)"),
        "crasher": launches(crasher, "raise SystemExit(3)"),
    }

    take_turn(commands, {}, 12.0, 1, lambda slug, exit_code: loops.append((slug, exit_code)))

    assert crasher.read_text(encoding="utf-8") == "xx"
    assert sleeper.read_text(encoding="utf-8") == "x"
    assert loops == [("crasher", 3)]


def test_a_timed_process_reports_its_exit_code_or_none_when_its_time_is_up(tmp_path: Path) -> None:
    with (tmp_path / "out").open("wb") as output:
        assert run_until([sys.executable, "-c", "print('done')"], {}, tmp_path, output, 60.0) == 0
        assert run_until(SLEEPER, {}, tmp_path, output, 0.5) is None
    assert (tmp_path / "out").read_text(encoding="utf-8").strip() == "done"
