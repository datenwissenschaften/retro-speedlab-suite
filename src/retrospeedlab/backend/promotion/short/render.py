import re
import subprocess
from dataclasses import dataclass
from pathlib import Path

import imageio_ffmpeg

from ..copy import ShortCopy, ShortVariant
from ..event import Footage, Soundtrack
from .clock import clocks, write_clocks
from .hud import GAME_HEIGHT, GAME_WIDTH, NATIVE, Hud, masks
from .layout import FONTS, HEIGHT, WIDTH
from .subtitles import subtitles
from .timeline import (
    FLASH_SECONDS,
    FRAME_RATE,
    HOLD_SECONDS,
    Beat,
    Cut,
    beat_of,
    cues,
    cut_of,
    marks,
    music_shift,
    story_cues,
)

SAMPLE_RATE = 48000
LOUDNESS_TARGET = -14.0
PEAK_LIMIT = 0.79
INTEGRATED = re.compile(r"I:\s+(-?[0-9.]+) LUFS")
FLASH_FADE_SECONDS = 0.15
MUSIC_LOUDNESS = -20.5
EFFECTS_UNDER_MUSIC = 12.0
EFFECTS_GAIN = MUSIC_LOUDNESS - EFFECTS_UNDER_MUSIC - LOUDNESS_TARGET
PULSE_BRIGHTNESS = 0.03
PULSE_DECAY_SECONDS = 0.1
TAME = "acompressor=threshold=0.2:ratio=3:attack=1:release=60:knee=4"
MUSIC_FADE_IN_SECONDS = 0.5
MUSIC_FADE_OUT_SECONDS = HOLD_SECONDS
LOW_PRIORITY = ("nice", "-n", "19", "ionice", "-c", "3")
ONE_THREAD = ("-threads", "1")
ONE_FILTER_THREAD = ("-filter_threads", "1", "-filter_complex_threads", "1")
GAME_PICTURE = "crop=ih*16/15:ih:0:0"
GAME_SCALE = WIDTH // GAME_WIDTH
EFFECTS_STREAM = "a:1"
MIX_STREAM = "a:0"
EFFECTS_PROBE = ("-map", f"0:{EFFECTS_STREAM}", "-frames:a", "1", "-f", "null", "-")
BACKDROP = (
    "split[back][front];"
    f"[back]scale={WIDTH}:{HEIGHT}:force_original_aspect_ratio=increase:flags=neighbor,"
    f"crop={WIDTH}:{HEIGHT},boxblur=48:2,eq=brightness=-0.3,lutyuv=y=clipval{{lift}}[backdrop];"
    f"[front]scale={GAME_WIDTH * GAME_SCALE}:{GAME_HEIGHT * GAME_SCALE}:flags=neighbor[game_picture];"
    f"[backdrop][game_picture]overlay=(W-w)/2:(H-h)/2,fps={FRAME_RATE},setsar=1,format=yuv420p"
)
AUDIO = f"aresample={SAMPLE_RATE},aformat=channel_layouts=stereo"
VIDEO_CODEC = ("-c:v", "libx264", "-preset", "slow", "-crf", "16", "-pix_fmt", "yuv420p", *ONE_THREAD)
AUDIO_CODEC = ("-c:a", "aac", "-b:a", "128k", "-ar", str(SAMPLE_RATE), "-movflags", "+faststart", *ONE_THREAD)


@dataclass(slots=True, frozen=True)
class Rendered:
    video: Path
    still: Path


def ffmpeg() -> str:
    return imageio_ffmpeg.get_ffmpeg_exe()


def seconds_of(video: Path) -> float:
    seconds = imageio_ffmpeg.count_frames_and_secs(str(video))[1]
    if seconds is None:
        raise ValueError(f"{video.name} has no duration")
    return seconds


def has_effects(video: Path) -> bool:
    probe = [ffmpeg(), "-v", "error", "-i", str(video), *EFFECTS_PROBE]
    return subprocess.run(probe, capture_output=True).returncode == 0


def picture(hud: Hud, cut: Cut, offset: float) -> str:
    return f"{GAME_PICTURE},{masks(hud, cut, offset)}"


def pulse(beat: Beat) -> str:
    since = f"mod(t+{beat.period - beat.first:.6f},{beat.period:.6f})"
    return f"{PULSE_BRIGHTNESS}*exp(-{since}/{PULSE_DECAY_SECONDS})"


def backdrop(beat: Beat | None) -> str:
    return BACKDROP.format(lift="" if beat is None else f",eq=brightness='{pulse(beat)}':eval=frame")


def soundtrack_mix(cut: Cut) -> list[str]:
    return [
        f"[game]{effects(cut)},volume={EFFECTS_GAIN:.1f}dB[effects]",
        f"[2:a]{AUDIO},{music(cut)}[tune]",
        f"[effects][tune]amix=inputs=2:duration=first:normalize=0,alimiter=limit={PEAK_LIMIT}:level=false[audio]",
    ]


def graph(cut: Cut, hud: Hud, captions: Path, beat: Beat | None) -> str:
    flash = f"fade=t=in:d={FLASH_FADE_SECONDS}:color=white"
    held = f"tpad=stop_mode=clone:stop_duration={HOLD_SECONDS}"
    text = f"{clocks(cut)},ass='{captions.name}':fontsdir='{FONTS.as_posix()}'"
    stream = MIX_STREAM if beat is None else EFFECTS_STREAM
    audio = [f"[game]{effects(cut)}[audio]"] if beat is None else soundtrack_mix(cut)
    return ";".join(
        [
            f"[1:v]{picture(hud, cut, cut.finish - FLASH_SECONDS)}[vflash]",
            f"[0:v]{picture(hud, cut, cut.start)}[vbody]",
            f"[1:{stream}]{AUDIO}[aflash]",
            f"[0:{stream}]{AUDIO}[abody]",
            "[vflash][aflash][vbody][abody]concat=n=2:v=1:a=1[vjoined][game]",
            f"[vjoined]{held},{backdrop(beat)},{flash},{text}[video]",
            *audio,
        ]
    )


def effects(cut: Cut) -> str:
    return f"apad=whole_dur={cut.total:.3f},loudnorm=I={LOUDNESS_TARGET}:TP=-1.5:LRA=11,aresample={SAMPLE_RATE},{TAME}"


def music(cut: Cut) -> str:
    fade_out = cut.total - MUSIC_FADE_OUT_SECONDS
    return (
        f"loudnorm=I={MUSIC_LOUDNESS}:TP=-2:LRA=11,aresample={SAMPLE_RATE},"
        f"afade=t=in:d={MUSIC_FADE_IN_SECONDS},afade=t=out:st={fade_out:.3f}:d={MUSIC_FADE_OUT_SECONDS}"
    )


def tune(soundtrack: Soundtrack | None, cut: Cut) -> list[str]:
    if soundtrack is None:
        return []
    start = soundtrack.start + music_shift(cut, soundtrack.bpm)
    return ["-ss", f"{start:.3f}", "-t", f"{cut.total:.3f}", *ONE_THREAD, "-i", str(soundtrack.music)]


def command(
    source: Path, soundtrack: Soundtrack | None, cut: Cut, beat: Beat | None, hud: Hud, captions: Path, target: Path
) -> list[str]:
    return [
        "-v", "error", "-y",
        "-ss", f"{cut.start:.3f}", "-t", f"{cut.body:.3f}", *ONE_THREAD, "-i", str(source),
        "-ss", f"{cut.finish - FLASH_SECONDS:.3f}", "-t", f"{FLASH_SECONDS:.3f}", *ONE_THREAD, "-i", str(source),
        *tune(soundtrack, cut),
        "-filter_complex", graph(cut, hud, captions, beat), "-map", "[video]", "-map", "[audio]",
        *VIDEO_CODEC, *AUDIO_CODEC, "-t", f"{cut.total:.3f}", str(target),
    ]  # fmt: skip


def run(arguments: list[str], directory: Path) -> str:
    throttled = [*LOW_PRIORITY, ffmpeg(), *ONE_FILTER_THREAD, *arguments]
    return subprocess.run(throttled, check=True, capture_output=True, text=True, cwd=directory).stderr


def loudness(video: Path) -> float:
    measured = run(
        ["-hide_banner", "-nostats", *ONE_THREAD, "-i", str(video), "-af", "ebur128", "-f", "null", "-"], video.parent
    )
    return float(INTEGRATED.findall(measured)[-1])


def leveled(mixed: Path, target: Path) -> None:
    gain = LOUDNESS_TARGET - loudness(mixed)
    volume = f"volume={gain:.2f}dB,alimiter=limit={PEAK_LIMIT}:level=false"
    run(
        ["-v", "error", "-y", *ONE_THREAD, "-i", str(mixed), "-c:v", "copy", "-af", volume, *AUDIO_CODEC, str(target)],
        target.parent,
    )


def render_short(
    footage: Footage,
    soundtrack: Soundtrack | None,
    hud: Hud,
    copy: ShortCopy,
    variant: ShortVariant,
    ending: str,
    directory: Path,
) -> Rendered:
    directory.mkdir(parents=True, exist_ok=True)
    cut, captions = cut_of(footage), directory / "captions.ass"
    mixed, video, still = directory / "mixed.mp4", directory / "short.mp4", directory / "still.png"
    beat = None if soundtrack is None else beat_of(cut, soundtrack.bpm)
    captions.write_text(subtitles([*marks(footage, cut, ending), *cues(copy, variant, cut, beat)]), encoding="utf-8")
    write_clocks(cut, directory)
    run(command(footage.video, soundtrack, cut, beat, hud, captions, mixed), directory)
    leveled(mixed, video)
    mixed.unlink()
    grab = ["-v", "error", "-y", "-ss", f"{cut.still_at:.3f}", *ONE_THREAD, "-i", str(video), "-frames:v", "1"]
    run([*grab, *ONE_THREAD, str(still)], directory)
    return Rendered(video, still)


def story_graph(body: float, captions: Path) -> str:
    total = body + HOLD_SECONDS
    held = f"tpad=stop_mode=clone:stop_duration={HOLD_SECONDS}"
    text = f"ass='{captions.name}':fontsdir='{FONTS.as_posix()}'"
    loud = f"loudnorm=I={LOUDNESS_TARGET}:TP=-1.5:LRA=11"
    return ";".join(
        [
            f"[0:v]{GAME_PICTURE},{NATIVE},{held},{backdrop(None)},{text}[video]",
            f"[0:{MIX_STREAM}]{AUDIO},apad=whole_dur={total:.3f},{loud},aresample={SAMPLE_RATE}[audio]",
        ]
    )


def render_story(source: Path, title: str, variant: ShortVariant, ending: str, directory: Path) -> Rendered:
    directory.mkdir(parents=True, exist_ok=True)
    body, captions = seconds_of(source), directory / "captions.ass"
    mixed, video, still = directory / "mixed.mp4", directory / "short.mp4", directory / "still.png"
    captions.write_text(subtitles(story_cues(title, variant.hook, ending, body)), encoding="utf-8")
    graph = ["-filter_complex", story_graph(body, captions), "-map", "[video]", "-map", "[audio]"]
    total = ["-t", f"{body + HOLD_SECONDS:.3f}"]
    run(
        ["-v", "error", "-y", *ONE_THREAD, "-i", str(source), *graph, *VIDEO_CODEC, *AUDIO_CODEC, *total, str(mixed)],
        directory,
    )
    leveled(mixed, video)
    mixed.unlink()
    grab = ["-v", "error", "-y", "-ss", f"{body / 2:.3f}", *ONE_THREAD, "-i", str(video), "-frames:v", "1"]
    run([*grab, *ONE_THREAD, str(still)], directory)
    return Rendered(video, still)
