import pyxel

from retrospeedlab.games.embercairn.draw import faded, solid
from retrospeedlab.games.embercairn.palette import CLEAR_KEY, MIST
from retrospeedlab.games.embercairn.sheet import spot
from retrospeedlab.games.shared.cutscene import Move

HERO, PROP, CLOSE = 2, 1, 3
STRIDE = 8
WALK = ("Sol walk 1", "Sol walk 2")
SHIVER = ("Sol cold 1", "Sol cold 2")
NOTE_RISE, NOTE_SWAY = 56, 5
BREATH_EVERY, BREATH_TRIP = 40, 24


def walk(
    names: tuple[str, ...], start: tuple[int, int], end: tuple[int, int], span: tuple[int, int], scale: int
) -> Move:
    return Move(names, STRIDE, start, end, span[0], span[1], 0, start[0] > end[0], scale)


def blit(name: str, x: int, y: int, flip: bool, scale: int) -> None:
    placement = spot(name)
    width, height = placement.width, placement.height
    left, top = x - width // 2, y - height * scale // 2 - height // 2
    pyxel.blt(
        left, top, placement.bank, placement.x, placement.y, -width if flip else width, height, CLEAR_KEY, scale=scale
    )


def act(move: Move, clock: int) -> None:
    if move.shown(clock):
        x, y = move.place(clock)
        blit(move.name(clock), x, y, move.flip, move.scale)


def notes(x: int, y: int, since: int, every: int) -> None:
    if since < 0:
        return
    for note in range(since // every + 1):
        rise = since - note * every
        if rise < NOTE_RISE:
            sway = round(pyxel.sin(rise * 6 + note * 70) * NOTE_SWAY)
            blit("Note", x + sway + (note % 3 - 1) * 5, y - rise, note % 2 == 1, PROP)


def breath(x: int, y: int, clock: int, facing: int) -> None:
    trip = clock % BREATH_EVERY
    if trip >= BREATH_TRIP:
        return
    faded(1 - trip / BREATH_TRIP)
    pyxel.circ(x + facing * trip // 3, y - trip // 4, 1 + trip // 8, MIST)
    solid()
