import pyxel

from retrospeedlab.games.deepset.palette import ASH, BONE, CLAY, CLEAR_KEY, GOLD, INK, NIGHT, STONE, UMBER
from retrospeedlab.games.deepset.sheet import FONT, spot
from retrospeedlab.games.shared.cutscene import Move
from retrospeedlab.games.shared.lab import LabInk

LAB_INK = LabInk(FONT, INK, CLAY, NIGHT, GOLD, UMBER, BONE, ASH, NIGHT, GOLD, UMBER)
SMALL, HERO, CLOSE = 1, 2, 4
STRIDE = 6
TAM_WALK = ("Tam stride", "Tam stand", "Tam pass", "Tam stand")
IVY_WALK = ("Ivy step", "Ivy")
CRACK_STEP = 6
CRACK_SWAY = (0, 3, -2, 2, -3, 1)
RING_FRAMES = 14
MARK_WIDTH = 8


def blit(name: str, x: int, y: int, flip: bool, scale: int) -> None:
    placement = spot(name)
    width, height = placement.width, placement.height
    left, top = x - width // 2, y - height * scale // 2 - height // 2
    pyxel.blt(
        left, top, placement.bank, placement.x, placement.y, -width if flip else width, height, CLEAR_KEY, scale=scale
    )


def person(
    names: tuple[str, ...], start: tuple[int, int], end: tuple[int, int], span: tuple[int, int], scale: int
) -> Move:
    return Move(names, STRIDE, start, end, span[0], span[1], 0, end[0] < start[0], scale)


def act(move: Move, clock: int) -> None:
    if move.shown(clock):
        x, y = move.place(clock)
        blit(move.name(clock), x, y, move.flip, move.scale)


def cup(x: int, y: int) -> None:
    pyxel.line(x - 6, y, x + 6, y, ASH)
    pyxel.rect(x - 4, y - 7, 9, 7, BONE)
    pyxel.line(x - 3, y - 6, x + 3, y - 6, CLAY)
    pyxel.rectb(x + 5, y - 6, 3, 4, BONE)


def bucket(x: int, y: int) -> None:
    pyxel.tri(x - 7, y - 12, x + 7, y - 12, x, y, STONE)
    pyxel.rect(x - 5, y - 12, 11, 12, STONE)
    pyxel.line(x - 7, y - 12, x + 7, y - 12, ASH)
    pyxel.rect(x - 5, y - 11, 11, 2, BONE)
    pyxel.line(x - 6, y - 13, x, y - 19, NIGHT)
    pyxel.line(x, y - 19, x + 6, y - 13, NIGHT)


def crack(x: int, bottom: int, top: int, color: int) -> None:
    for step, y in enumerate(range(bottom, top, -CRACK_STEP)):
        low, high = CRACK_SWAY[step % len(CRACK_SWAY)], CRACK_SWAY[(step + 1) % len(CRACK_SWAY)]
        pyxel.line(x + low, y, x + high, max(top, y - CRACK_STEP), color)


def ring(x: int, y: int, age: int) -> None:
    if 0 <= age < RING_FRAMES:
        pyxel.circb(x, y, 2 + age // 2, BONE if age < RING_FRAMES // 2 else ASH)


def mark(x: int, y: int, color: int) -> None:
    pyxel.line(x, y, x + MARK_WIDTH, y, color)
