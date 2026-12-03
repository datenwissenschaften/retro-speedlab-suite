import subprocess
import sys
from pathlib import Path

from retrospeedlab.engine.video import ENCODINGS
from retrospeedlab.search.settings import PathSettings, VideoSettings
from retrospeedlab.search.speedrun.encoders import encoder_slot

RENDERER = "retrospeedlab.engine.cli"
MP4 = ".mp4"


def render_video(paths: PathSettings, video: VideoSettings, movies: list[Path]) -> list[Path]:
    for movie in movies:
        command = [
            sys.executable,
            "-m",
            RENDERER,
            "video",
            str(paths.collection),
            str(movie),
            str(movie.with_suffix(MP4)),
            video.encoder,
        ]
        with encoder_slot(video.max_encoders):
            subprocess.run(command, check=True, capture_output=True, text=True)
    return [movie.with_suffix(MP4) for movie in movies]


def stack_videos(left: Path, right: Path, stacked: Path, video: VideoSettings) -> Path:
    command = ["ffmpeg", "-loglevel", "error", "-y", "-i", str(left), "-i", str(right)]
    command += ["-filter_complex", "hstack=inputs=2", *ENCODINGS[video.encoder], str(stacked)]
    with encoder_slot(video.max_encoders):
        subprocess.run(command, check=True, capture_output=True, text=True)
    return stacked
