import pyxel

from retrospeedlab.games.hushbeat.palette import (
    BONE,
    CLEAR_KEY,
    FOG,
    GOLD,
    INK,
    NIGHT,
    ORANGE,
    PINK,
    PLUM,
    WOOD,
)
from retrospeedlab.games.hushbeat.sheet import FONT, spot
from retrospeedlab.games.shared.cutscene import Move
from retrospeedlab.games.shared.lab import LabInk

LAB_INK = LabInk(FONT, INK, PLUM, NIGHT, GOLD, WOOD, BONE, FOG, NIGHT, GOLD, WOOD)
PROP, HERO, CLOSE = 1, 2, 3
STRIDE = 6
WALK = ("Juno side step", "Juno side")
NOTE_RISE, NOTE_SWAY = 64, 6
NOTE_COLORS = (GOLD, BONE, PINK)
KEY_TURN = 15


def blit(name: str, x: int, y: int, flip: bool, scale: int) -> None:
    placement = spot(name)
    width, height = placement.width, placement.height
    left, top = x - width // 2, y - height * scale // 2 - height // 2
    pyxel.blt(
        left, top, placement.bank, placement.x, placement.y, -width if flip else width, height, CLEAR_KEY, scale=scale
    )


def walker(start: tuple[int, int], end: tuple[int, int], span: tuple[int, int]) -> Move:
    return Move(WALK, STRIDE, start, end, span[0], span[1], 0, end[0] < start[0], HERO)


def act(move: Move, clock: int) -> None:
    if move.shown(clock):
        x, y = move.place(clock)
        blit(move.name(clock), x, y, move.flip, move.scale)


def note(x: int, y: int, color: int) -> None:
    pyxel.circ(x, y, 1, color)
    pyxel.line(x + 1, y, x + 1, y - 5, color)
    pyxel.line(x + 1, y - 5, x + 3, y - 3, color)


def notes(x: int, y: int, since: int, every: tuple[int, int], drift: int) -> None:
    if since < 0:
        return
    for count in range(min(since // every[0] + 1, every[1])):
        rise = since - count * every[0]
        if rise < NOTE_RISE:
            sway = round(pyxel.sin(rise * 6 + count * 70) * NOTE_SWAY) + rise * drift // 4
            note(x + sway + (count % 3 - 1) * 6, y - rise, NOTE_COLORS[count % 3])


def bird(x: int, y: int, scale: int, singing: bool, winding: int) -> None:
    blit("Tin bird sing" if singing else "Tin bird", x, y, False, scale)
    turn = winding * KEY_TURN
    key_x, key_y = x - 6 * scale, y - 5 * scale
    reach = 2 * scale
    pyxel.line(key_x - pyxel.cos(turn) * reach, key_y, key_x + pyxel.cos(turn) * reach, key_y, ORANGE)
