import math
import wave
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path
from typing import cast

import numpy as np
import pyxel
from numpy.typing import NDArray

from retrospeedlab.engine.cartridge import FRAME_RATE

SAMPLE_RATE = 22050
SAMPLE_BYTES = 2
LOOP = "loop"
CUE_FILE = "cue.wav"
TRACK_FILE = "soundtrack.wav"
EFFECTS_FILE = "effects.wav"
CUED = ("play", "playm", "stop")


@dataclass(slots=True, frozen=True)
class Cue:
    frame: int
    channels: frozenset[int]
    sequences: tuple[tuple[int, ...], ...]
    loop: bool
    music: bool


def looped(options: dict[str, bool]) -> bool:
    if set(options) - {LOOP}:
        raise ValueError(f"The soundtrack plays sounds with no option but {LOOP}: {options}")
    return options == {LOOP: True}


def sound_list(sound: object) -> tuple[int, ...]:
    if isinstance(sound, int):
        return (sound,)
    if isinstance(sound, list):
        items = cast(list[object], sound)
        numbers = [number for number in items if isinstance(number, int)]
        if len(numbers) == len(items):
            return tuple(numbers)
    raise ValueError(f"The soundtrack plays sounds by their numbers, not {sound!r}")


class CueSheet:
    def __init__(self) -> None:
        self.cues: list[Cue] = []
        self.frame = 0

    def play(self, channel: int, sound: object, **options: bool) -> None:
        loop = looped(options)
        self.cues.append(Cue(self.frame, frozenset({channel}), (sound_list(sound),), loop, loop))

    def playm(self, music: int, **options: bool) -> None:
        sequences = tuple(tuple(sequence) for sequence in pyxel.musics[music].seqs)
        channels = frozenset(channel for channel, sequence in enumerate(sequences) if sequence)
        self.cues.append(Cue(self.frame, channels, sequences, looped(options), True))

    def stop(self, *channels: int) -> None:
        stopped = frozenset(channels or range(pyxel.NUM_CHANNELS))
        self.cues.append(Cue(self.frame, stopped, (), False, False))


@contextmanager
def cued(sheet: CueSheet) -> Iterator[None]:
    originals = (pyxel.play, pyxel.playm, pyxel.stop)
    for name, replacement in zip(CUED, (sheet.play, sheet.playm, sheet.stop), strict=True):
        setattr(pyxel, name, replacement)
    try:
        yield
    finally:
        for name, original in zip(CUED, originals, strict=True):
            setattr(pyxel, name, original)


def sample_at(frame: int) -> int:
    return round(frame * SAMPLE_RATE / FRAME_RATE)


def sound_seconds(number: int) -> float:
    seconds = pyxel.sounds[number].total_sec()
    return math.inf if seconds is None else seconds


def length(cue: Cue) -> float:
    return max((sum(sound_seconds(number) for number in sequence) for sequence in cue.sequences), default=0.0)


def ends(cue: Cue, later: list[Cue], frames: int) -> int:
    return next((after.frame for after in later if after.channels & cue.channels), frames)


def rendered(cue: Cue, seconds: float, folder: Path) -> NDArray[np.int16]:
    music = pyxel.Music()
    music.set(*(list(sequence) for sequence in cue.sequences))
    path = folder / CUE_FILE
    music.save(str(path), seconds)
    with wave.open(str(path)) as cue_wave:
        return np.frombuffer(cue_wave.readframes(cue_wave.getnframes()), dtype=np.int16)


def write_wave(path: Path, mixed: NDArray[np.int32]) -> Path:
    samples = np.clip(mixed, np.iinfo(np.int16).min, np.iinfo(np.int16).max).astype(np.int16)
    with wave.open(str(path), "wb") as track:
        track.setnchannels(1)
        track.setsampwidth(SAMPLE_BYTES)
        track.setframerate(SAMPLE_RATE)
        track.writeframes(samples.tobytes())
    return path


def mix(cues: list[Cue], frames: int, folder: Path) -> tuple[Path, Path]:
    mixed = np.zeros(sample_at(frames), dtype=np.int32)
    effects = np.zeros_like(mixed)
    for index, cue in enumerate(cues):
        available = (ends(cue, cues[index + 1 :], frames) - cue.frame) / FRAME_RATE
        seconds = available if cue.loop else min(available, length(cue))
        if not cue.sequences or seconds <= 0:
            continue
        start = sample_at(cue.frame)
        samples = rendered(cue, seconds, folder)[: len(mixed) - start]
        mixed[start : start + len(samples)] += samples
        if not cue.music:
            effects[start : start + len(samples)] += samples
    return write_wave(folder / TRACK_FILE, mixed), write_wave(folder / EFFECTS_FILE, effects)
