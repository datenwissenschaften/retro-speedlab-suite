from collections.abc import Callable
from dataclasses import dataclass

import pyxel

from retrospeedlab.games.shared.font import ADVANCE, GLYPH_HEIGHT, FontSheet, text_width, write, write_shadowed

TYPE_DELAY = 8
TYPE_EVERY = 2
FADE_FRAMES = 10
SKIP_HINT = "START: SKIP"
BAND_HEIGHT = 40
CAPTIONS_ABOVE = 0
CAPTIONS_BELOW = 200
TEXT_TOP = 7
LINE_GAP = 11
HINT_TOP = 29
HINT_MARGIN = 6
CURSOR_BLINK = 8
RIVET_EVERY = 16

Scene = Callable[[int], None]
Blit = Callable[[str, int, int, bool, int], None]


@dataclass(slots=True, frozen=True)
class Move:
    names: tuple[str, ...]
    rate: int
    start: tuple[int, int]
    end: tuple[int, int]
    begin: int
    finish: int
    hop: int
    flip: bool
    scale: int

    def shown(self, clock: int) -> bool:
        return self.begin <= clock < self.finish

    def place(self, clock: int) -> tuple[int, int]:
        span = self.finish - self.begin
        done = max(0, min(span, clock - self.begin))
        x = self.start[0] + (self.end[0] - self.start[0]) * done // span
        y = self.start[1] + (self.end[1] - self.start[1]) * done // span
        return x, y - 4 * self.hop * done * (span - done) // (span * span)

    def name(self, clock: int) -> str:
        return self.names[max(0, clock - self.begin) // self.rate % len(self.names)]


@dataclass(slots=True, frozen=True)
class Shot:
    frames: int
    scene: Scene
    moves: tuple[Move, ...]
    lines: tuple[str, ...]
    cue: str


@dataclass(slots=True, frozen=True)
class Cutscene:
    shots: tuple[Shot, ...]
    band_top: int

    @property
    def frames(self) -> int:
        return sum(shot.frames for shot in self.shots)


@dataclass(slots=True, frozen=True)
class CaptionInk:
    font: FontSheet
    text: int
    shadow: int
    band: int
    edge: int
    hint: int


def next_shot(ram: bytearray, timer: int, shot: int, cutscene: Cutscene) -> bool:
    if ram[timer]:
        return False
    ram[shot] += 1
    if ram[shot] == len(cutscene.shots):
        return True
    ram[timer] = cutscene.shots[ram[shot]].frames
    return False


def opens(cutscene: Cutscene, shot: int, timer: int) -> bool:
    return shot < len(cutscene.shots) and timer == cutscene.shots[shot].frames


def typed_by(lines: tuple[str, ...]) -> int:
    return TYPE_DELAY + TYPE_EVERY * sum(len(line) for line in lines)


def typed(lines: tuple[str, ...], clock: int) -> tuple[str, ...]:
    left = max(0, (clock - TYPE_DELAY) // TYPE_EVERY)
    shown: list[str] = []
    for line in lines:
        shown.append(line[:left])
        left = max(0, left - len(line))
    return tuple(shown)


def fade(clock: int, frames: int, color: int) -> None:
    edge = min(clock, frames - 1 - clock)
    if edge >= FADE_FRAMES:
        return
    pyxel.dither((FADE_FRAMES - edge) / (FADE_FRAMES + 1))
    pyxel.rect(0, 0, pyxel.width, pyxel.height, color)
    pyxel.dither(1.0)


def draw_band(top: int, lines: tuple[str, ...], clock: int, ink: CaptionInk) -> None:
    pyxel.rect(0, top, pyxel.width, BAND_HEIGHT, ink.band)
    edge = top + BAND_HEIGHT - 2 if top == CAPTIONS_ABOVE else top
    pyxel.rect(0, edge, pyxel.width, 2, ink.edge)
    for x in range(RIVET_EVERY // 2, pyxel.width, RIVET_EVERY):
        pyxel.pset(x, edge + (top != CAPTIONS_ABOVE), ink.band)
    shown = typed(lines, clock)
    for row, (line, part) in enumerate(zip(lines, shown, strict=True)):
        left, y = (pyxel.width - text_width(line, 1)) // 2, top + TEXT_TOP + row * LINE_GAP
        write_shadowed(ink.font, left, y, part, (ink.text, ink.shadow), 1)
        if part and len(part) < len(line) and clock // CURSOR_BLINK % 2:
            pyxel.rect(left + len(part) * ADVANCE, y, ADVANCE - 1, GLYPH_HEIGHT, ink.edge)
    hint_left = pyxel.width - HINT_MARGIN - text_width(SKIP_HINT, 1)
    write(ink.font, hint_left, top + HINT_TOP, SKIP_HINT, ink.hint, 1)


def draw_cutscene(cutscene: Cutscene, shot: int, timer: int, blit: Blit, ink: CaptionInk) -> None:
    current = cutscene.shots[shot]
    clock = current.frames - timer
    current.scene(clock)
    pyxel.camera()
    for move in current.moves:
        if move.shown(clock):
            x, y = move.place(clock)
            blit(move.name(clock), x, y, move.flip, move.scale)
    fade(clock, current.frames, ink.band)
    draw_band(cutscene.band_top, current.lines, clock, ink)
