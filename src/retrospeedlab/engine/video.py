import subprocess
from enum import StrEnum
from pathlib import Path
from tempfile import TemporaryDirectory

from retrospeedlab.engine.cartridge import FRAME_RATE, SCREEN_HEIGHT, SCREEN_WIDTH, Sound, load_cartridge
from retrospeedlab.engine.movie import Movie, replay
from retrospeedlab.engine.screen import HEADLESS
from retrospeedlab.engine.soundtrack import Cue, CueSheet, cued, mix

PIXEL_SCALE = 2
CONTAINER = ("-pix_fmt", "yuv420p", "-movflags", "+faststart")


class Encoder(StrEnum):
    X264 = "libx264"
    NVENC = "h264_nvenc"


ENCODINGS = {
    Encoder.X264: ("-c:v", Encoder.X264, "-preset", "veryfast", "-crf", "26", *CONTAINER),
    Encoder.NVENC: (
        *("-c:v", Encoder.NVENC, "-preset", "p7", "-tune", "hq", "-rc", "vbr"),
        *("-cq", "37", "-b:v", "0", "-bf", "3", *CONTAINER),
    ),
}
AUDIO_ENCODING = ("-c:a", "aac", "-b:a", "96k")
STEMS = (
    *("-map", "0:v", "-map", "1:a", "-map", "2:a", *AUDIO_ENCODING),
    *("-metadata:s:a:1", "handler_name=effects", "-disposition:a:0", "default", "-disposition:a:1", "0"),
)
PROBE_FRAME = ("-f", "lavfi", "-i", f"color=size={SCREEN_WIDTH * PIXEL_SCALE}x{SCREEN_HEIGHT * PIXEL_SCALE}")


def require_encoder(encoder: Encoder) -> None:
    with TemporaryDirectory() as directory:
        command = ["ffmpeg", "-loglevel", "error", *PROBE_FRAME, "-frames:v", "1", *ENCODINGS[encoder]]
        probe = subprocess.run([*command, str(Path(directory) / "probe.mp4")], capture_output=True, text=True)
    if probe.returncode != 0:
        raise RuntimeError(f"ffmpeg cannot encode with {encoder}: {probe.stderr}")


def cues_of(movie: Movie, collection: Path) -> list[Cue] | None:
    cartridge = load_cartridge(collection, movie.cartridge)
    if not isinstance(cartridge, Sound):
        return None
    HEADLESS.stage(movie.cartridge, cartridge)
    sheet = CueSheet()
    with cued(sheet):
        for frame, console in enumerate(replay(movie, collection, False)):
            sheet.frame = frame
            cartridge.play_sound(console.state())
    return sheet.cues


def audio_command(soundtrack: tuple[Path, Path]) -> list[str]:
    full, effects = soundtrack
    return ["-i", str(full), "-i", str(effects), *STEMS]


def encoder_command(video: Path, soundtrack: tuple[Path, Path] | None, encoder: Encoder) -> list[str]:
    command = ["ffmpeg", "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24"]
    command += ["-s", f"{SCREEN_WIDTH}x{SCREEN_HEIGHT}", "-framerate", f"{FRAME_RATE:.6f}", "-i", "pipe:"]
    if soundtrack is not None:
        command += audio_command(soundtrack)
    scale = f"scale={SCREEN_WIDTH * PIXEL_SCALE}:{SCREEN_HEIGHT * PIXEL_SCALE}:flags=neighbor"
    return [*command, "-vf", scale, *ENCODINGS[encoder], str(video)]


def render_video(movie: Movie, collection: Path, video: Path, encoder: Encoder) -> Path:
    video.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory() as directory:
        cues = cues_of(movie, collection)
        soundtrack = None if cues is None else mix(cues, len(movie.frames), Path(directory))
        with subprocess.Popen(encoder_command(video, soundtrack, encoder), stdin=subprocess.PIPE) as ffmpeg:
            if ffmpeg.stdin is None:
                raise RuntimeError("ffmpeg opened no input pipe")
            for console in replay(movie, collection, False):
                ffmpeg.stdin.write(console.get_screen().tobytes())
            ffmpeg.stdin.close()
            if ffmpeg.wait() != 0:
                raise RuntimeError(f"ffmpeg failed to encode {video.name}")
    return video
