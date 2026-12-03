import multiprocessing
import os
from pathlib import Path
from typing import Any

import msgspec

from retrospeedlab.engine.atomic import READABLE, atomic_write
from retrospeedlab.search.settings import PathSettings, VideoSettings
from retrospeedlab.search.speedrun.journal import now
from retrospeedlab.search.speedrun.movie import Segment, recorded
from retrospeedlab.search.speedrun.report import Course
from retrospeedlab.search.speedrun.routes import FULL_RUN, Leg
from retrospeedlab.search.speedrun.run_view import render_run_view
from retrospeedlab.search.speedrun.runner import SegmentRunner, Start
from retrospeedlab.search.speedrun.screen import Cut
from retrospeedlab.search.speedrun.search import Crossing
from retrospeedlab.search.speedrun.video import render_video, stack_videos
from retrospeedlab.search.workflow.wrapper import WrapperClass

MOVIE = "movie"
COMPARE = "compare"
RUN = "run"
SCREEN_MOVIE = "screen.movie"
MOVIE_MEMORY = "movie-ram.json"
COMPARE_PIECES = ("compare-before.movie", "compare-after.movie")
COMPARE_VIDEO = "compare.mp4"
RUN_PIECES = "run.msgpack"
RUN_VIDEO = "run.mp4"
LOW_PRIORITY = 19
SPAWN = multiprocessing.get_context("spawn")


def movie_field(first: str, frame_rate: float, segments: list[Segment]) -> dict[str, Any]:
    played, origin = 0, first
    cuts: list[dict[str, Any]] = []
    for segment in segments:
        frames = len(segment.pressed)
        cuts.append({"state": origin, "reached": segment.state, "start_frame": played, "frames": frames})
        played, origin = played + frames, segment.state
    return {"frames": played, "seconds": played / frame_rate, "frame_rate": frame_rate, "segments": cuts}


def movie_cut(course: Course, leg: Leg, segments: list[Segment], recording: bytes, memory: dict[str, Any]) -> Cut:
    key = msgspec.msgpack.encode([leg.name, *(segment.pressed for segment in segments)])
    field = {**movie_field(leg.entry.state, course.frame_rate, segments), "part": leg.name}
    return Cut(key, (recording,), field, {MOVIE_MEMORY: memory})


def run_cut(course: Course, segments: list[Segment]) -> Cut:
    key = msgspec.msgpack.encode([segment.pressed for segment in segments])
    field = {**movie_field(course.first, course.frame_rate, segments), "part": FULL_RUN}
    return Cut(key, (msgspec.msgpack.encode(segments),), field, {})


def compare_cut(runner: SegmentRunner, start: Start, before: Segment, after: Crossing) -> Cut:
    recordings = (recorded(runner, start, before.pressed), recorded(runner, start, after.pressed.tolist()))
    field = {"state": after.end.state, "before_frames": len(before.pressed), "after_frames": after.frames, "at": now()}
    return Cut(b"".join(recordings), recordings, field, {})


def render_movie(paths: PathSettings, video: VideoSettings, directory: Path, recordings: tuple[bytes, ...]) -> Path:
    recording = directory / SCREEN_MOVIE
    atomic_write(recording, recordings[0], READABLE)
    return render_video(paths, video, [recording])[0]


def render_compare(paths: PathSettings, video: VideoSettings, directory: Path, recordings: tuple[bytes, ...]) -> Path:
    pieces = [directory / name for name in COMPARE_PIECES]
    for piece, recording in zip(pieces, recordings, strict=True):
        atomic_write(piece, recording, READABLE)
    before, after = render_video(paths, video, pieces)
    return stack_videos(before, after, directory / COMPARE_VIDEO, video)


def render_low_priority(wrapper: WrapperClass, config: Path, pieces: Path, video: Path) -> None:
    os.nice(LOW_PRIORITY)
    render_run_view(wrapper, config, pieces, video)


def render_run(wrapper: WrapperClass, config: Path, directory: Path, recordings: tuple[bytes, ...]) -> Path:
    pieces, video = directory / RUN_PIECES, directory / RUN_VIDEO
    atomic_write(pieces, recordings[0], READABLE)
    rendering = SPAWN.Process(target=render_low_priority, args=(wrapper, config, pieces, video), name="run-view")
    rendering.start()
    rendering.join()
    if rendering.exitcode != 0:
        raise RuntimeError(f"The run view of {pieces} stopped with exit code {rendering.exitcode}")
    return video
