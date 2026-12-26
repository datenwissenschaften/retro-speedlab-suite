import pyxel

from retrospeedlab.games.shared.cutscene import Move
from retrospeedlab.games.shared.lab import LabInk
from retrospeedlab.games.zenith_rush.palette import (
    CRIMSON,
    DUSK,
    NAVY,
    ORANGE,
    SILVER,
    VIOLET,
    VOID,
    WHITE,
    YELLOW,
)
from retrospeedlab.games.zenith_rush.sheet import FONT, spot

CLOSE, HERO, PROP = 3, 2, 1
STRIDE = 8
NOTE_RISE, NOTE_SWAY = 70, 6
LAB_INK = LabInk(FONT, VOID, DUSK, NAVY, YELLOW, ORANGE, WHITE, SILVER, NAVY, YELLOW, VIOLET)
HOT_INK = LabInk(FONT, VOID, VIOLET, DUSK, YELLOW, CRIMSON, WHITE, SILVER, NAVY, YELLOW, DUSK)


def blit(name: str, x: int, y: int, flip: bool, scale: int) -> None:
    piece = spot(name)
    width, height = piece.width, piece.height
    left, top = x - width // 2, y - height * scale // 2 - height // 2
    pyxel.blt(left, top, piece.bank, piece.x, piece.y, -width if flip else width, height, VOID, scale=scale)


def act(move: Move, clock: int) -> None:
    if move.shown(clock):
        x, y = move.place(clock)
        blit(move.name(clock), x, y, move.flip, move.scale)


def pose(names: tuple[str, ...], spot_at: tuple[int, int], span: tuple[int, int], scale: int) -> Move:
    return Move(names, STRIDE, spot_at, spot_at, span[0], span[1], 0, False, scale)


def glide(name: str, start: tuple[int, int], end: tuple[int, int], span: tuple[int, int], hop: int) -> Move:
    return Move((name,), STRIDE, start, end, span[0], span[1], hop, False, PROP)


def notes(x: int, y: int, since: int, every: int) -> None:
    if since < 0:
        return
    for note in range(since // every + 1):
        rise = since - note * every
        if rise >= NOTE_RISE:
            continue
        sway = round(pyxel.sin(rise * 6 + note * 70) * NOTE_SWAY)
        blit(("Note", "Notes")[note % 2], x + sway + (note % 3 - 1) * 6, y - rise, False, PROP)


def ring(x: int, y: int, radius: int, clock: int) -> None:
    pyxel.circb(x, y, radius, WHITE if clock % 2 else YELLOW)
    pyxel.circb(x, y, radius + 2, ORANGE)
