import pyxel

from retrospeedlab.games.quilt_night.draw import label
from retrospeedlab.games.quilt_night.palette import (
    CLEAR_KEY,
    CREAM,
    GOLD,
    INK,
    MOON,
    NIGHT,
    OCHRE,
    PLUM,
    ROSE,
    RUST,
    SAGE,
    SILVER,
    TEAL,
    WOOD,
)
from retrospeedlab.games.quilt_night.sheet import FONT, spot
from retrospeedlab.games.shared.cutscene import Move
from retrospeedlab.games.shared.lab import FLOOR_Y, LabInk

LAB_INK = LabInk(FONT, INK, RUST, WOOD, GOLD, OCHRE, CREAM, SILVER, NIGHT, GOLD, WOOD)
PROP, HERO, CLOSE = 1, 2, 3
STRIDE = 8
MUM_COLORS = {SILVER: OCHRE, PLUM: TEAL}
CHAIR_X = 112
LAP_Y = FLOOR_Y - 14
ZED_RISE, ZED_EVERY = 48, 24
NOTE_RISE = 60


def blit(name: str, x: int, y: int, flip: bool, scale: int) -> None:
    piece = spot(name)
    width, height = piece.width, piece.height
    left, top = x - width // 2, y - height * scale // 2 - height // 2
    pyxel.blt(left, top, piece.bank, piece.x, piece.y, -width if flip else width, height, CLEAR_KEY, scale=scale)


def act(move: Move, clock: int) -> None:
    if move.shown(clock):
        x, y = move.place(clock)
        blit(move.name(clock), x, y, move.flip, move.scale)


def pose(names: tuple[str, ...], at: tuple[int, int], span: tuple[int, int], scale: int) -> Move:
    return Move(names, STRIDE, at, at, span[0], span[1], 0, False, scale)


def mum(x: int, y: int, scale: int) -> None:
    for old, new in MUM_COLORS.items():
        pyxel.pal(old, new)
    blit("Gran awake", x, y, False, scale)
    pyxel.pal()


def chair(x: int, floor: int, rock: int) -> None:
    pyxel.rect(x - 15 + rock, floor - 58, 30, 40, WOOD)
    pyxel.rect(x - 12 + rock, floor - 55, 24, 34, OCHRE)
    pyxel.rect(x - 18, floor - 22, 36, 4, WOOD)
    pyxel.line(x - 22, floor - 1 - abs(rock), x + 22, floor - 1 + abs(rock), WOOD)
    pyxel.line(x - 22, floor - abs(rock), x + 22, floor + abs(rock), OCHRE)


def gran(name: str, x: int, clock: int, scale: int) -> int:
    rock = round(pyxel.sin(clock * 3) * 2)
    chair(x, FLOOR_Y, rock)
    blit(name, x + rock, FLOOR_Y - 2, False, scale)
    return rock


def zeds(x: int, y: int, clock: int) -> None:
    for count in range(clock // ZED_EVERY + 1):
        rise = clock - count * ZED_EVERY
        if 0 <= rise < ZED_RISE:
            label(x + rise // 4 + count % 2 * 3, y - rise, "Z", MOON, 1 + (rise > ZED_RISE // 2))


def note(x: int, y: int, color: int) -> None:
    pyxel.circ(x, y, 1, color)
    pyxel.line(x + 1, y, x + 1, y - 5, color)
    pyxel.line(x + 1, y - 5, x + 3, y - 3, color)


def notes(x: int, y: int, since: int, every: int) -> None:
    if since < 0:
        return
    for count in range(since // every + 1):
        rise = since - count * every
        if rise < NOTE_RISE:
            sway = round(pyxel.sin(rise * 6 + count * 70) * 5)
            note(x + sway + count % 3 * 5, y - rise, (GOLD, CREAM, ROSE)[count % 3])


def heart(x: int, y: int, color: int) -> None:
    pyxel.circ(x - 2, y, 2, color)
    pyxel.circ(x + 2, y, 2, color)
    pyxel.tri(x - 4, y + 1, x + 4, y + 1, x, y + 6, color)


def pincushion(x: int, y: int, radius: int) -> None:
    pyxel.circ(x, y, radius, ROSE)
    for part in (-1, 0, 1):
        pyxel.line(x + part * radius // 2, y - radius + 2, x + part * radius // 2, y + radius - 2, PLUM)
    pyxel.tri(x - radius // 3, y - radius, x + radius // 3, y - radius, x, y - radius - radius // 3, SAGE)
