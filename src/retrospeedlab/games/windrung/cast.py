import pyxel

from retrospeedlab.games.shared.cutscene import Move
from retrospeedlab.games.shared.lab import LabInk
from retrospeedlab.games.windrung.palette import (
    BRICK,
    CLEAR_KEY,
    EARTH,
    GOLD,
    INK,
    MIST,
    NIGHT,
    SLATE,
    STRAW,
    WHITE,
)
from retrospeedlab.games.windrung.sheet import FONT, spot

LAB_INK = LabInk(FONT, INK, EARTH, NIGHT, GOLD, BRICK, WHITE, MIST, NIGHT, GOLD, SLATE)
PROP, HERO, CLOSE = 1, 2, 3
STRIDE = 6
WALK = ("Brisa step", "Brisa")
NOTE_RISE, NOTE_SWAY = 64, 6
FLICKER = 3


def blit(name: str, x: int, y: int, flip: bool, scale: int) -> None:
    placement = spot(name)
    width, height = placement.width, placement.height
    left, top = x - width // 2, y - height * scale // 2 - height // 2
    pyxel.blt(
        left, top, placement.bank, placement.x, placement.y, -width if flip else width, height, CLEAR_KEY, scale=scale
    )


def person(names: tuple[str, ...], start: tuple[int, int], end: tuple[int, int], span: tuple[int, int]) -> Move:
    return Move(names, STRIDE, start, end, span[0], span[1], 0, start[0] < end[0], HERO)


def act(move: Move, clock: int) -> None:
    if move.shown(clock):
        x, y = move.place(clock)
        blit(move.name(clock), x, y, move.flip, move.scale)


def balloon(x: int, y: int, scale: int, clock: int, burning: bool) -> None:
    blit("Balloon", x, y, False, scale)
    blit("Harp", x + 7 * scale, y - scale, False, scale)
    if burning:
        blit("Flame tall" if clock // FLICKER % 2 else "Flame", x + scale // 2, y - 6 * scale, False, scale)


def note(x: int, y: int, color: int) -> None:
    pyxel.circ(x, y, 1, color)
    pyxel.line(x + 1, y, x + 1, y - 5, color)
    pyxel.line(x + 1, y - 5, x + 3, y - 3, color)


def notes(x: int, y: int, since: int, every: int, drift: int) -> None:
    if since < 0:
        return
    for count in range(since // every + 1):
        rise = since - count * every
        if rise < NOTE_RISE:
            sway = round(pyxel.sin(rise * 6 + count * 70) * NOTE_SWAY) + rise * drift // 4
            note(x + sway + (count % 3 - 1) * 6, y - rise, (GOLD, WHITE, STRAW)[count % 3])


def letter(x: int, y: int, width: int, height: int) -> None:
    pyxel.rect(x, y, width, height, WHITE)
    pyxel.rectb(x, y, width, height, NIGHT)
    pyxel.line(x, y, x + width // 2, y + height // 2, SLATE)
    pyxel.line(x + width - 1, y, x + width // 2, y + height // 2, SLATE)
    pyxel.rect(x + width - 6, y + 2, 4, 4, BRICK)


def rain(clock: int, top: int, bottom: int) -> None:
    for drop in range(40):
        x = (drop * 53 + clock * 3) % pyxel.width
        y = top + (drop * 37 + clock * 7) % (bottom - top)
        pyxel.line(x, y, x - 2, y + 5, MIST)
