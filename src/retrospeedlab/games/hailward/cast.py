import pyxel

from retrospeedlab.games.hailward.palette import (
    AMBER,
    CLEAR_KEY,
    FOAM,
    INK,
    LAMP,
    MIST,
    NIGHT,
    RUST,
    TIMBER,
)
from retrospeedlab.games.hailward.sheet import FONT, SPRITE_BANK, spot
from retrospeedlab.games.shared.cutscene import Move
from retrospeedlab.games.shared.lab import LabInk

LAB_INK = LabInk(FONT, INK, RUST, TIMBER, AMBER, RUST, FOAM, MIST, NIGHT, LAMP, TIMBER)
PROP, HERO = 1, 2
STRIDE = 8
MEG_RUN = ("Meg step", "Meg")
NOTE_RISE, NOTE_SWAY = 60, 5
NOTE_COLORS = (LAMP, AMBER, FOAM)


def blit(name: str, x: int, y: int, flip: bool, scale: int) -> None:
    placement = spot(name)
    width, height = placement.width, placement.height
    left, top = x - width // 2, y - height * scale // 2 - height // 2
    pyxel.blt(left, top, SPRITE_BANK, placement.x, 0, -width if flip else width, height, CLEAR_KEY, scale=scale)


def act(move: Move, clock: int) -> None:
    if move.shown(clock):
        x, y = move.place(clock)
        blit(move.name(clock), x, y, move.flip, move.scale)


def pose(names: tuple[str, ...], at: tuple[int, int], span: tuple[int, int], scale: int) -> Move:
    return Move(names, STRIDE, at, at, span[0], span[1], 0, False, scale)


def note(x: int, y: int, color: int) -> None:
    pyxel.circ(x, y, 1, color)
    pyxel.line(x + 1, y, x + 1, y - 5, color)
    pyxel.line(x + 1, y - 5, x + 3, y - 3, color)


# The horn's three notes rise one after another, like Meg's old tune.
def horn_notes(x: int, y: int, since: int, every: int) -> None:
    if since < 0:
        return
    for count in range(min(3, since // every + 1)):
        rise = since - count * every
        if rise < NOTE_RISE:
            sway = round(pyxel.sin(rise * 6 + count * 70) * NOTE_SWAY)
            note(x + sway + count * 7, y - rise - count * 4, NOTE_COLORS[count])


def hailstones(clock: int, count: int, speed: int, top: int, bottom: int) -> None:
    for stone in range(count):
        x = (stone * 61 + clock * 2) % pyxel.width
        y = top + (stone * 43 + clock * speed) % (bottom - top)
        blit("Hailstone" if stone % 3 else "Chip", x, y, False, PROP)


def steam_puff(x: int, y: int, since: int) -> None:
    if not 0 <= since < 30:
        return
    for puff in range(3):
        pyxel.circ(x + (puff - 1) * 4, y - since // 2 - puff * 2, 2 + since // 10, FOAM if puff % 2 else MIST)
