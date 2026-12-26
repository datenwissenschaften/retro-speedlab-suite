import pyxel

from retrospeedlab.games.drumfort.palette import BRASS, BRONZE, CREAM, GOLD, INK, MAROON, NIGHT, RUST, STEEL
from retrospeedlab.games.drumfort.sheet import FONT, spot
from retrospeedlab.games.shared.cutscene import Move
from retrospeedlab.games.shared.lab import LabInk

PROP, HERO, CLOSE = 1, 2, 3
STRIDE = 8
NOTE_RISE, NOTE_SWAY = 56, 5
LAB_INK = LabInk(FONT, INK, MAROON, NIGHT, BRASS, RUST, CREAM, STEEL, NIGHT, GOLD, BRONZE)


def walk(names: tuple[str, ...], start: tuple[int, int], end: tuple[int, int], span: tuple[int, int]) -> Move:
    return Move(names, STRIDE, start, end, span[0], span[1], 0, False, HERO)


def stand(names: tuple[str, ...], spot_at: tuple[int, int], span: tuple[int, int], scale: int) -> Move:
    return Move(names, STRIDE * 2, spot_at, spot_at, span[0], span[1], 0, False, scale)


def blit(name: str, x: int, y: int, flip: bool, scale: int) -> None:
    piece = spot(name)
    width, height = piece.width, piece.height
    left, top = x - width // 2, y - height * scale // 2 - height // 2
    pyxel.blt(left, top, piece.bank, piece.x, piece.y, -width if flip else width, height, INK, scale=scale)


def act(move: Move, clock: int) -> None:
    if move.shown(clock):
        x, y = move.place(clock)
        blit(move.name(clock), x, y, move.flip, move.scale)


def cast(moves: tuple[Move, ...], clock: int) -> None:
    for move in moves:
        act(move, clock)


def notes(x: int, y: int, since: int, every: int) -> None:
    if since < 0:
        return
    for note in range(since // every + 1):
        rise = since - note * every
        if rise < NOTE_RISE:
            sway = round(pyxel.sin(rise * 6 + note * 70) * NOTE_SWAY)
            blit("Note", x + sway + (note % 3 - 1) * 5, y - rise, False, PROP + note % 2)


def hearts(x: int, y: int, since: int) -> None:
    for beat in range(3):
        rise = since - beat * 14
        if 0 < rise < 50:
            sway = round(pyxel.sin(rise * 8 + beat * 90) * 4)
            heart(x + sway + beat * 6, y - rise)


def heart(x: int, y: int) -> None:
    pyxel.circ(x - 2, y, 2, RUST)
    pyxel.circ(x + 2, y, 2, RUST)
    pyxel.tri(x - 4, y + 1, x + 4, y + 1, x, y + 6, RUST)
    pyxel.pset(x - 2, y - 1, CREAM)
