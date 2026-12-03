from collections.abc import Callable
from pathlib import Path

import msgspec
import numpy as np
import pytest

from retrospeedlab.search.speedrun import footage
from retrospeedlab.search.speedrun.footage import render_run, run_cut
from retrospeedlab.search.speedrun.journal import Split
from retrospeedlab.search.speedrun.movie import Segment
from retrospeedlab.search.speedrun.report import Course
from retrospeedlab.search.speedrun.routes import FULL_RUN
from retrospeedlab.search.speedrun.run_panel import GAME_WIDTH, HEIGHT, WIDTH, Moment, annotated
from tests.search.fakes import FAKE_GAME, FRAME_RATE, FakeWrapper

COURSE = Course({}, "PowerOn", FRAME_RATE, {}, 1, FAKE_GAME)
SEGMENTS = [Segment("Play", [[0, 1]] * 2, b"a", False), Segment("Goal", [[1, 0]] * 3, b"b", True)]


def test_the_run_view_scales_the_game_and_writes_the_panel_beside_it():
    screen = np.zeros((240, 256, 3), dtype=np.uint8)
    screen[10, 20] = (255, 255, 255)
    moment = Moment(59, 1.0, "Level1", [Split("Intro", 0.5, 0.5)], {"Lives": 3, "X": None})

    frame = annotated(screen, "Comet Courier", moment)

    assert frame.shape == (HEIGHT, WIDTH, 3)
    assert (frame[20:22, 40:42] == 255).all()
    assert (frame[80:96, 100:116] == 0).all()
    assert frame[:, GAME_WIDTH:].any()


class Rendering:
    def __init__(self, exit_code: int, renderings: list["Rendering"]) -> None:
        self.exit_code, self.renderings = exit_code, renderings
        self.target: Callable[..., None] | None = None
        self.args: tuple[object, ...] = ()
        self.exitcode: int | None = None

    def Process(self, target: Callable[..., None], args: tuple[object, ...], name: str) -> "Rendering":
        self.target, self.args = target, args
        self.renderings.append(self)
        return self

    def start(self) -> None:
        self.exitcode = self.exit_code

    def join(self) -> None:
        return None


def test_the_full_run_is_cut_from_its_pieces_and_rendered_at_low_priority(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    renderings: list[Rendering] = []
    run_cut_shown = run_cut(COURSE, SEGMENTS)
    monkeypatch.setattr(footage, "SPAWN", Rendering(0, renderings))

    video = render_run(FakeWrapper, tmp_path / "config.yaml", tmp_path, run_cut_shown.recordings)

    assert video == tmp_path / "run.mp4"
    assert msgspec.msgpack.decode((tmp_path / "run.msgpack").read_bytes(), type=list[Segment]) == SEGMENTS
    assert renderings[0].target is footage.render_low_priority and renderings[0].args[0] is FakeWrapper
    assert (run_cut_shown.field["part"], run_cut_shown.field["frames"]) == (FULL_RUN, 5)
    assert run_cut(COURSE, SEGMENTS[:1]).key != run_cut_shown.key


def test_a_run_view_that_fails_stops_the_screen(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr(footage, "SPAWN", Rendering(1, []))

    with pytest.raises(RuntimeError, match="exit code 1"):
        render_run(FakeWrapper, tmp_path / "config.yaml", tmp_path, run_cut(COURSE, SEGMENTS).recordings)
