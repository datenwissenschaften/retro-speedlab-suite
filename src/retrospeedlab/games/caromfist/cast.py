import pyxel

from retrospeedlab.games.caromfist.palette import (
    BARK,
    BRASS,
    CLEAR_KEY,
    CORAL,
    FOG,
    INK,
    NIGHT,
    PEACH,
    RUST,
    WHITE,
    WOOD,
)
from retrospeedlab.games.caromfist.sheet import FONT, SPRITE_BANK, spot
from retrospeedlab.games.shared.cutscene import Move
from retrospeedlab.games.shared.lab import LabInk

LAB_INK = LabInk(FONT, INK, RUST, BARK, BRASS, WOOD, WHITE, FOG, NIGHT, BRASS, BARK)
PROP, HERO = 1, 2
STRIDE = 8
WALK = ("Tamsin walk", "Tamsin")
NOTE_RISE = 60
FOLDS = 5


def blit(name: str, x: int, y: int, flip: bool, scale: int) -> None:
    piece = spot(name)
    width, height = piece.width, piece.height
    left, top = x - width // 2, y - height * scale // 2 - height // 2
    pyxel.blt(left, top, SPRITE_BANK, piece.x, piece.y, -width if flip else width, height, CLEAR_KEY, scale=scale)


def spun(name: str, x: int, y: int, turn: int, scale: int) -> None:
    piece = spot(name)
    left, top = x - piece.width // 2, y - piece.height // 2
    pyxel.blt(left, top, SPRITE_BANK, piece.x, piece.y, piece.width, piece.height, CLEAR_KEY, turn, scale)


def act(move: Move, clock: int) -> None:
    if move.shown(clock):
        x, y = move.place(clock)
        blit(move.name(clock), x, y, move.flip, move.scale)


def pose(names: tuple[str, ...], at: tuple[int, int], span: tuple[int, int], flip: bool) -> Move:
    return Move(names, STRIDE, at, at, span[0], span[1], 0, flip, HERO)


def accordion(x: int, y: int, squeeze: int) -> None:
    width = 10 + squeeze
    pyxel.rect(x - width // 2 - 6, y - 8, 6, 16, RUST)
    pyxel.rect(x + width // 2, y - 8, 6, 16, RUST)
    for fold in range(FOLDS):
        fx = x - width // 2 + fold * width // FOLDS
        pyxel.line(fx, y - 7, fx + width // FOLDS, y + 7, CORAL)
        pyxel.line(fx, y + 7, fx + width // FOLDS, y - 7, WHITE)
    pyxel.pset(x - width // 2 - 3, y - 4, BRASS)
    pyxel.pset(x + width // 2 + 3, y - 4, BRASS)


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
            note(x + sway + count % 3 * 6, y - rise, (BRASS, WHITE, CORAL)[count % 3])


def cone(x: int, y: int) -> None:
    for chip in range(5):
        pyxel.rect(x - 4 + chip * 2, y - 6 - chip % 2 * 2, 2, 6, PEACH)
    pyxel.tri(x - 5, y - 2, x + 5, y - 2, x, y + 8, WHITE)
    pyxel.line(x - 5, y - 2, x, y + 8, WOOD)
