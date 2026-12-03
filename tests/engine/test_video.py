import json
import subprocess
import wave
from pathlib import Path

import numpy as np
import pytest
import pyxel

from retrospeedlab.engine import video
from retrospeedlab.engine.cartridge import load_cartridge
from retrospeedlab.engine.collection import DEMO_COLLECTION
from retrospeedlab.engine.console import Console
from retrospeedlab.engine.movie import record
from retrospeedlab.engine.screen import HEADLESS
from retrospeedlab.engine.soundtrack import CueSheet, cued, mix
from retrospeedlab.engine.video import Encoder, render_video, require_encoder
from tests.engine.test_console import DEMO, RIGHT

CHEER_SOUND = 0
SONG = 0
SONG_FRAMES = 60


def streams(video: Path) -> list[dict[str, object]]:
    command = ["ffprobe", "-v", "error", "-show_entries", "stream=codec_type,width,height", "-of", "json", str(video)]
    return json.loads(subprocess.run(command, capture_output=True, text=True, check=True).stdout)["streams"]


def audio_names(video: Path) -> list[str]:
    command = ["ffprobe", "-v", "error", "-select_streams", "a", "-show_entries", "stream_tags=handler_name"]
    return subprocess.run(
        [*command, "-of", "csv=p=0", str(video)], capture_output=True, text=True, check=True
    ).stdout.split()


def samples(track: Path) -> np.ndarray:
    with wave.open(str(track)) as opened:
        return np.frombuffer(opened.readframes(opened.getnframes()), dtype=np.int16)


def test_a_movie_renders_to_a_doubled_video_with_its_sound(tmp_path: Path):
    movie = record(Console(DEMO_COLLECTION, DEMO, False), np.array([RIGHT] * 200, dtype=np.int8))
    video = render_video(movie, DEMO_COLLECTION, tmp_path / "walk.mp4", Encoder.X264)
    found = streams(video)
    assert {"codec_type": "video", "width": 512, "height": 480} in found
    assert {"codec_type": "audio"} in found
    assert audio_names(video) == ["SoundHandler", "effects"]


def test_music_plays_in_the_full_mix_but_not_in_the_effects(tmp_path: Path):
    HEADLESS.stage(DEMO, load_cartridge(DEMO_COLLECTION, DEMO))
    pyxel.musics[SONG].set([CHEER_SOUND], [], [], [])
    sheet = CueSheet()
    with cued(sheet):
        pyxel.playm(SONG, loop=True)
    full, effects = mix(sheet.cues, SONG_FRAMES, tmp_path)
    assert samples(full).any()
    assert not samples(effects).any()


def test_an_encoder_ffmpeg_opens_passes_the_probe():
    require_encoder(Encoder.X264)


def test_an_encoder_ffmpeg_cannot_open_fails_the_probe(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setitem(video.ENCODINGS, Encoder.NVENC, ("-c:v", "missing_encoder"))
    with pytest.raises(RuntimeError, match="h264_nvenc"):
        require_encoder(Encoder.NVENC)
