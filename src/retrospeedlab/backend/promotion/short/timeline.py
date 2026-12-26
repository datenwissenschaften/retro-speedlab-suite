from dataclasses import dataclass
from urllib.parse import urlsplit

from retrospeedlab.addresses import GAMES_URL

from ..copy import ShortCopy, ShortVariant
from ..event import Footage

FRAME_RATE = 60
FRAME_SECONDS = 1 / FRAME_RATE
FLASH_SECONDS = 0.8
HOLD_SECONDS = 1.5
BODY_MAX_SECONDS = 28.0
LEAD_SECONDS = 12.0
HOOK_SECONDS = 2.4
CAPTION_SECONDS = 2.4
SHORTEST_CUE_SECONDS = 0.8
BEATS_PER_BAR = 4
SECONDS_PER_MINUTE = 60.0
HOOK = "Hook"
CAPTION = "Caption"
TITLE = "Title"
DELTA = "Delta"
SITE = "Site"
SPOTLIGHT = "Spotlight"
END_CARD = "EndCard"
SITE_NAME = urlsplit(GAMES_URL).netloc
LINE_BREAK = r"\N"


@dataclass(slots=True, frozen=True)
class Cut:
    start: float
    end: float
    level_start: float
    final: bool

    @property
    def finish(self) -> float:
        return self.end - FRAME_SECONDS

    @property
    def body(self) -> float:
        return self.finish - self.start

    @property
    def finish_at(self) -> float:
        return FLASH_SECONDS + self.body

    @property
    def total(self) -> float:
        return self.finish_at + HOLD_SECONDS

    @property
    def still_at(self) -> float:
        return self.finish_at + HOLD_SECONDS / 2


@dataclass(slots=True, frozen=True)
class Beat:
    first: float
    period: float

    def snapped(self, seconds: float) -> float:
        return self.first + round((seconds - self.first) / self.period) * self.period


@dataclass(slots=True, frozen=True)
class Cue:
    start: float
    end: float
    text: str
    style: str


def cut_of(footage: Footage) -> Cut:
    start = max(0.0, footage.seconds - BODY_MAX_SECONDS, footage.level_start - LEAD_SECONDS)
    return Cut(start, footage.seconds, footage.level_start, footage.final)


def music_shift(cut: Cut, bpm: float) -> float:
    bar = BEATS_PER_BAR * SECONDS_PER_MINUTE / bpm
    return round(cut.finish_at / bar) * bar - cut.finish_at


def beat_of(cut: Cut, bpm: float) -> Beat:
    period = SECONDS_PER_MINUTE / bpm
    return Beat(-music_shift(cut, bpm) % period, period)


def on_beat(beat: Beat | None, seconds: float) -> float:
    return seconds if beat is None else beat.snapped(seconds)


def captions(copy: ShortCopy, cut: Cut, beat: Beat | None) -> list[Cue]:
    start_from = on_beat(beat, max(FLASH_SECONDS + max(cut.level_start - cut.start, 0.0), HOOK_SECONDS))
    start_until = on_beat(beat, min(start_from + CAPTION_SECONDS, cut.finish_at))
    middle = (start_until + cut.finish_at) / 2
    half = min(CAPTION_SECONDS, cut.finish_at - start_until) / 2
    cues = [
        Cue(start_from, start_until, copy.start, CAPTION),
        Cue(on_beat(beat, middle - half), on_beat(beat, middle + half), copy.chase, CAPTION),
        Cue(cut.finish_at, cut.total, copy.finish, CAPTION),
    ]
    return [cue for cue in cues if cue.end - cue.start >= SHORTEST_CUE_SECONDS]


def cues(copy: ShortCopy, variant: ShortVariant, cut: Cut, beat: Beat | None) -> list[Cue]:
    return [Cue(0.0, on_beat(beat, HOOK_SECONDS), variant.hook, HOOK), *captions(copy, cut, beat)]


def story_cues(title: str, hook: str, ending: str, body: float) -> list[Cue]:
    total = body + HOLD_SECONDS
    return [
        Cue(0.0, total, title, TITLE),
        Cue(0.0, HOOK_SECONDS, hook, HOOK),
        Cue(0.0, body, SITE_NAME, SITE),
        Cue(body, total, f"{ending}{LINE_BREAK}{SITE_NAME}", END_CARD),
    ]


def marks(footage: Footage, cut: Cut, ending: str) -> list[Cue]:
    shown = [
        Cue(0.0, cut.total, footage.title, TITLE),
        Cue(0.0, FLASH_SECONDS, SITE_NAME, SPOTLIGHT),
        Cue(FLASH_SECONDS, cut.finish_at, SITE_NAME, SITE),
        Cue(cut.finish_at, cut.total, f"{ending}{LINE_BREAK}{SITE_NAME}", END_CARD),
    ]
    if footage.saved is None:
        return shown
    delta = f"-{footage.saved:.2f} s"
    return [*shown, Cue(0.0, FLASH_SECONDS, delta, DELTA), Cue(cut.finish_at, cut.total, delta, DELTA)]
