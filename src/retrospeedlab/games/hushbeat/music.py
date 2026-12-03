from dataclasses import dataclass

from retrospeedlab.games.hushbeat.songs import Song
from retrospeedlab.games.hushbeat.tuning import BEATS_PER_BAR, STEPS_PER_BEAT

STEPS_PER_BAR = BEATS_PER_BAR * STEPS_PER_BEAT
NOTE_NAMES = ("c", "c#", "d", "d#", "e", "f", "f#", "g", "g#", "a", "a#", "b")
SEMITONES = len(NOTE_NAMES)
REST = "r"
SILENT = "."
OCTAVE_UP, FIFTH_UP = 12, 7
BASS_STEPS = {"R": 0, "O": OCTAVE_UP, "F": FIFTH_UP}
DRUMS = {"k": ("f0", "7"), "s": ("g2", "5"), "h": ("a4", "2")}
LEAD_VOLUME, BASS_VOLUME = "5", "6"
VIBRATO_FROM = 4
FADE_FROM = 3


@dataclass(slots=True, frozen=True)
class Voice:
    notes: str
    tones: str
    volumes: str
    effects: str


def pitch(name: str) -> int:
    return NOTE_NAMES.index(name[:-1]) + int(name[-1]) * SEMITONES


def note_name(number: int) -> str:
    octave, index = divmod(number, SEMITONES)
    return f"{NOTE_NAMES[index]}{octave}"


def held_effects(length: int) -> str:
    if length < FADE_FROM:
        return "n" * length
    middle = "".join("v" if index >= VIBRATO_FROM else "n" for index in range(1, length - 1))
    return "n" + middle + "f"


def lead_voice(bar: str, tone: str) -> Voice:
    notes, effects = "", ""
    for token in bar.split():
        name, length_text = token.split(":")
        length = int(length_text)
        notes += REST * length if name == REST else name * length
        effects += "n" * length if name == REST else held_effects(length)
    steps = sum(int(token.split(":")[1]) for token in bar.split())
    if steps != STEPS_PER_BAR:
        raise ValueError(f"A lead bar lasts {STEPS_PER_BAR} steps, not {steps}: {bar}")
    return Voice(notes, tone, LEAD_VOLUME, effects)


def bass_voice(root: str, pattern: str) -> Voice:
    notes = "".join(REST if mark == SILENT else note_name(pitch(root) + BASS_STEPS[mark]) for mark in pattern)
    return Voice(notes, "t", BASS_VOLUME, "f" * len(pattern))


def drum_voice(pattern: str) -> Voice:
    hits = [DRUMS[mark] if mark in DRUMS else (REST, "0") for mark in pattern]
    return Voice("".join(note for note, _ in hits), "n", "".join(volume for _, volume in hits), "f" * len(pattern))


def song_voices(song: Song) -> tuple[tuple[Voice, Voice, Voice], ...]:
    if len(song.lead) != len(song.roots):
        raise ValueError("A song needs one root per lead bar")
    return tuple(
        (lead_voice(bar, song.tone), bass_voice(root, song.bass), drum_voice(song.drums))
        for bar, root in zip(song.lead, song.roots)
    )
