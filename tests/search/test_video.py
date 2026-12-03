from pathlib import Path

import msgspec
import numpy as np
import pytest

from retrospeedlab.engine.cartridge import BUTTONS
from retrospeedlab.engine.collection import DEMO_COLLECTION, cartridge_name
from retrospeedlab.engine.console import Console
from retrospeedlab.engine.movie import record
from retrospeedlab.engine.video import Encoder
from retrospeedlab.search.settings import VideoSettings, load_config
from retrospeedlab.search.speedrun import video
from tests.search.fakes import write_config

RIGHT = np.array([name == "RIGHT" for name in BUTTONS], dtype=np.int8)


def test_a_movie_is_rendered_by_the_engine_into_an_mp4_beside_it(tmp_path: Path):
    movie = tmp_path / "tas.movie"
    walk = Console(DEMO_COLLECTION, cartridge_name(DEMO_COLLECTION, "walk"), False)
    movie.write_bytes(msgspec.msgpack.encode(record(walk, np.array([RIGHT] * 30))))

    rendered = video.render_video(
        load_config(write_config(tmp_path)).paths, VideoSettings(encoder=Encoder.X264, max_encoders=1), [movie]
    )

    assert rendered == [tmp_path / "tas.mp4"]
    assert rendered[0].stat().st_size > 0


def test_two_videos_are_stacked_side_by_side(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    commands: list[list[str]] = []

    def run(command: list[str], check: bool, capture_output: bool, text: bool) -> None:
        commands.append(command)

    monkeypatch.setattr(video.subprocess, "run", run)

    stacked = video.stack_videos(
        tmp_path / "a.mp4",
        tmp_path / "b.mp4",
        tmp_path / "ab.mp4",
        VideoSettings(encoder=Encoder.NVENC, max_encoders=1),
    )

    assert stacked == tmp_path / "ab.mp4"
    assert commands[0][commands[0].index("-filter_complex") + 1] == "hstack=inputs=2"
    assert commands[0][commands[0].index("-c:v") + 1] == "h264_nvenc"
