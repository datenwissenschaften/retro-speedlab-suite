import hashlib
import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import httpx
import numpy as np
import pytest

from retrospeedlab.engine.video import Encoder
from retrospeedlab.search.ram import RamInfo, Shown, ram
from retrospeedlab.search.route.position import Position
from retrospeedlab.search.settings import GameSettings, VideoSettings, load_config
from retrospeedlab.search.speedrun import footage
from retrospeedlab.search.speedrun.footage import compare_cut, movie_cut, movie_field, render_compare, render_movie
from retrospeedlab.search.speedrun.movie import Segment, memory_field, memory_sample
from retrospeedlab.search.speedrun.report import Course
from retrospeedlab.search.speedrun.routes import Leg
from retrospeedlab.search.speedrun.runner import SegmentRunner, Start
from retrospeedlab.search.speedrun.screen import Cut, Render, Screen
from retrospeedlab.search.speedrun.search import Crossing
from retrospeedlab.search.ui.video_upload import VideoUpload
from tests.search.fakes import saving_environment, write_config

Upload = tuple[bytes, str, dict[str, dict[str, Any]]]
COURSE = Course({}, "PowerOn", 60.0, {}, 0, GameSettings("walk", 1, "Walk", "1.0.0", "DEMO", "walk.cartridge"))
LEG = Leg("Level 1", Start("PowerOn", b"", None), None)
SEGMENTS = [Segment("Play", [[0, 1]] * 2, b"", False), Segment("Boss", [[1, 0]] * 3, b"", False)]
MEMORY = {"every": 6, "keys": ["lives"], "samples": [[3]]}


def renderer(directory: Path) -> Render:
    def render(recordings: tuple[bytes, ...]) -> Path:
        video = directory / "video.mp4"
        video.write_bytes(b"mp4:" + b"".join(recordings))
        return video

    return render


@dataclass(frozen=True)
class FlakyUpload(VideoUpload):
    outcomes: list[bool]
    uploads: list[Upload]

    def put(self, video: Path, version: str, attachments: dict[str, dict[str, Any]]) -> None:
        if not self.outcomes.pop(0):
            raise httpx.ConnectError("down")
        self.uploads.append((video.read_bytes(), version, attachments))


def flaky_upload(outcomes: list[bool], uploads: list[Upload]) -> FlakyUpload:
    return FlakyUpload("https://api.test", "key", "movie.mp4", outcomes, uploads)


def cut(recording: bytes, field: dict[str, Any]) -> Cut:
    return Cut(recording, (recording,), field, {})


def test_the_movie_names_where_each_segment_starts_plays_and_what_it_reaches() -> None:
    assert movie_field("PowerOn", 60.0, SEGMENTS) == {
        "frames": 5,
        "seconds": 5 / 60.0,
        "frame_rate": 60.0,
        "segments": [
            {"state": "PowerOn", "reached": "Play", "start_frame": 0, "frames": 2},
            {"state": "Play", "reached": "Boss", "start_frame": 2, "frames": 3},
        ],
    }


def test_a_changed_movie_is_rendered_uploaded_with_its_memory_and_shown_once(tmp_path: Path) -> None:
    render = renderer(tmp_path)
    recording, shown, uploads = b"movie", list[dict[str, Any]](), list[Upload]()
    movies = Screen("movie", render, flaky_upload([True], uploads), shown.append)
    movies.start()

    movies.queue(movie_cut(COURSE, LEG, SEGMENTS, recording, MEMORY))
    movies.queue(movie_cut(COURSE, LEG, SEGMENTS, recording, MEMORY))
    movies.settle()

    version = hashlib.sha256(b"mp4:movie").hexdigest()[:12]
    assert uploads == [(b"mp4:movie", version, {"movie-ram.json": MEMORY})]
    assert shown == [{"version": version, **movie_field("PowerOn", 60.0, SEGMENTS), "part": "Level 1"}]


def test_an_upload_is_retried_until_the_backend_takes_it(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    render = renderer(tmp_path)
    monkeypatch.setattr("retrospeedlab.search.speedrun.screen.RETRY_SECONDS", 0.0)
    shown, uploads = list[dict[str, Any]](), list[Upload]()
    movies = Screen("movie", render, flaky_upload([False, True], uploads), shown.append)

    movies.present(cut(b"movie", {"frames": 1}))

    assert len(uploads) == 1 and len(shown) == 1


def test_a_finished_render_is_uploaded_and_shown_even_when_a_newer_one_waits(tmp_path: Path) -> None:
    render = renderer(tmp_path)
    shown, uploads = list[dict[str, Any]](), list[Upload]()
    movies = Screen("movie", render, flaky_upload([True], uploads), shown.append)
    movies.pending = cut(b"newer", {"frames": 2})

    movies.present(cut(b"older", {"frames": 1}))

    version = hashlib.sha256(b"mp4:older").hexdigest()[:12]
    assert [upload[:2] for upload in uploads] == [(b"mp4:older", version)]
    assert shown == [{"version": version, "frames": 1}]


def test_a_failed_upload_is_not_retried_once_a_newer_render_waits(tmp_path: Path) -> None:
    render = renderer(tmp_path)
    shown, uploads = list[dict[str, Any]](), list[Upload]()
    movies = Screen("movie", render, flaky_upload([False], uploads), shown.append)
    movies.pending = cut(b"newer", {"frames": 2})

    movies.present(cut(b"older", {"frames": 1}))

    assert uploads == []
    assert shown == []


def test_a_video_without_an_upload_is_shown_locally(tmp_path: Path) -> None:
    render = renderer(tmp_path)
    shown: list[dict[str, Any]] = []

    Screen("compare", render, None, shown.append).present(cut(b"movie", {"frames": 1}))

    assert shown[0]["frames"] == 1


def flaky_render(directory: Path, failures: int) -> Render:
    render = renderer(directory)

    def attempt(recordings: tuple[bytes, ...]) -> Path:
        nonlocal failures
        if failures:
            failures -= 1
            raise subprocess.CalledProcessError(1, ["python"], "", "OpenEncodeSessionEx failed")
        return render(recordings)

    return attempt


def test_a_video_that_does_not_render_is_retried_until_it_renders(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr("retrospeedlab.search.speedrun.screen.RETRY_SECONDS", 0.0)
    shown: list[dict[str, Any]] = []

    Screen("movie", flaky_render(tmp_path, 2), None, shown.append).present(cut(b"movie", {"frames": 1}))

    assert shown[0]["frames"] == 1


def test_a_failed_render_is_not_retried_once_a_newer_cut_waits(tmp_path: Path) -> None:
    shown: list[dict[str, Any]] = []
    movies = Screen("movie", flaky_render(tmp_path, 1), None, shown.append)
    movies.pending = cut(b"newer", {"frames": 2})

    movies.present(cut(b"older", {"frames": 1}))

    assert shown == []


def test_the_movie_and_the_comparison_render_from_their_recordings(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    rendered: list[list[str]] = []

    def render_video(paths: object, video: VideoSettings, recordings: list[Path]) -> list[Path]:
        rendered.append([recording.read_bytes().decode() for recording in recordings])
        return [recording.with_suffix(".mp4") for recording in recordings]

    stacks: list[tuple[str, str, str]] = []

    def stack_videos(left: Path, right: Path, stacked: Path, video: VideoSettings) -> Path:
        stacks.append((left.name, right.name, stacked.name))
        return stacked

    monkeypatch.setattr(footage, "render_video", render_video)
    monkeypatch.setattr(footage, "stack_videos", stack_videos)
    paths = load_config(write_config(tmp_path)).paths
    video = VideoSettings(encoder=Encoder.X264, max_encoders=1)

    movie = render_movie(paths, video, tmp_path, (b"run",))
    compare = render_compare(paths, video, tmp_path, (b"old", b"new"))

    assert movie == tmp_path / "screen.mp4"
    assert compare == tmp_path / "compare.mp4"
    assert stacks == [("compare-before.mp4", "compare-after.mp4", "compare.mp4")]
    assert rendered == [["run"], ["old", "new"]]


def test_a_faster_piece_is_recorded_beside_the_old_one_from_the_same_start(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    pieces: list[tuple[Start, int]] = []

    def recorded(runner: SegmentRunner, start: Start, pressed: list[list[int]]) -> bytes:
        pieces.append((start, len(pressed)))
        return f"piece{len(pressed)}".encode()

    monkeypatch.setattr(footage, "recorded", recorded)
    start = Start("Play", b"start", None)
    after = Crossing(Start("Boss", b"", None), np.zeros((2, 2), np.int8), False, ("Boss",))

    compared = compare_cut(SegmentRunner(saving_environment(tmp_path)), start, SEGMENTS[1], after)

    assert pieces == [(start, 3), (start, 2)]
    assert compared.recordings == (b"piece3", b"piece2")
    assert {key: compared.field[key] for key in ("state", "before_frames", "after_frames")} == {
        "state": "Boss",
        "before_frames": 3,
        "after_frames": 2,
    }
    assert "at" in compared.field


@dataclass
class StageRam(RamInfo):
    shown = {"stage": Shown("Stage", True), "lives": Shown("Lives", False), "x": Shown("X", False)}
    stage: int = ram(0)
    lives: int = ram(1)

    def describe(self) -> dict[str, int]:
        return {"stage": self.stage, "lives": self.lives}

    def position(self) -> Position | None:
        return Position(self.stage, 10, 20, 5, False) if self.lives else None


@dataclass
class UndeclaredRam(RamInfo):
    lives: int = ram(0)


def test_the_movie_memory_shows_the_declared_fields_by_label_and_counts_indexes_from_one() -> None:
    memory = memory_field([memory_sample(StageRam(0, 3)), memory_sample(StageRam(1, 0))])

    assert memory == {"every": 6, "keys": ["Stage", "Lives", "X"], "samples": [[1, 3, 10], [2, 0, None]]}
    with pytest.raises(TypeError, match="UndeclaredRam must declare shown"):
        memory_sample(UndeclaredRam(3))
    with pytest.raises(ValueError, match="memory"):
        memory_field([{"lives": 3}, {"score": 1}])
