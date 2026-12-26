import pyxel

from retrospeedlab.games.fusehop.cast import blit
from retrospeedlab.games.fusehop.palette import CLAY, CREAM, DEEP, INK, OCHRE, RUST, SHADOW, STONE, TIMBER
from retrospeedlab.games.fusehop.sheet import FONT
from retrospeedlab.games.shared.lab import LabInk, draw_bricks

ROOM = 20
LAB_INK = LabInk(FONT, INK, SHADOW, DEEP, OCHRE, RUST, CREAM, STONE, DEEP, OCHRE, TIMBER)
DARK_INK = LabInk(FONT, INK, DEEP, INK, OCHRE, SHADOW, CREAM, STONE, DEEP, OCHRE, TIMBER)
RATTLE_EVERY, RATTLE_FRAMES = 60, 20
CUPS = 3
DUST = 10
BAR_GAP = 8
CELLAR_FLOOR = 184


def rattling(clock: int) -> bool:
    return clock % RATTLE_EVERY < RATTLE_FRAMES


def shelf(x: int, y: int, scale: int, shaking: bool, clock: int) -> None:
    pyxel.rect(x - 4, y, CUPS * 10 * scale + 8, 3, TIMBER)
    pyxel.line(x - 4, y, x + CUPS * 10 * scale + 3, y, OCHRE)
    for bracket in (x, x + CUPS * 10 * scale):
        pyxel.tri(bracket, y + 3, bracket + 4, y + 3, bracket, y + 9, TIMBER)
    for cup in range(CUPS):
        jiggle = (clock // 2 + cup) % 3 - 1 if shaking else 0
        blit("Teacup", x + 5 * scale + cup * 10 * scale + jiggle, y + 1 - abs(jiggle), False, scale)


def dust(clock: int, top: int) -> None:
    for speck in range(DUST):
        x = (speck * 37 + 11) % pyxel.width
        y = top + (clock * 2 + speck * 19) % 80
        pyxel.pset(x, y, STONE)


def cellar_wall(ink: LabInk, top: int) -> None:
    draw_bricks(ink, 0, top, pyxel.width, CELLAR_FLOOR)
    pyxel.rect(0, CELLAR_FLOOR, pyxel.width, pyxel.height - CELLAR_FLOOR, ink.wood)
    pyxel.line(0, CELLAR_FLOOR, pyxel.width, CELLAR_FLOOR, ink.brass)
    for x in range(0, pyxel.width, 32):
        pyxel.line(x, CELLAR_FLOOR + 1, x, pyxel.height, ink.dark)


def cage(x: int, bottom: int, size: int, door: bool) -> None:
    half, height = size // 2, size * 5 // 4
    top = bottom - height
    pyxel.circb(x, top + half, half, OCHRE)
    pyxel.rect(x - half, top + half, size + 1, height - half, INK)
    pyxel.rect(x - half, top + half, size + 1, height - half - 4, DEEP)
    pyxel.circ(x, top - 3, 3, OCHRE)
    pyxel.circ(x, top - 3, 1, DEEP)
    for bar in range(x - half + BAR_GAP // 2, x + half, BAR_GAP):
        reach = half * half - (bar - x) ** 2
        lift = round(reach**0.5)
        pyxel.line(bar, top + half - lift, bar, bottom - 4, OCHRE)
    pyxel.rect(x - half - 2, bottom - 4, size + 5, 5, CLAY)
    pyxel.line(x - half - 2, bottom - 4, x + half + 2, bottom - 4, OCHRE)
    pyxel.line(x - half + 6, bottom - size // 2, x + half - 6, bottom - size // 2, TIMBER)
    if door:
        left = x + half - size // 3
        pyxel.rect(left, bottom - size // 2 + 2, size // 3, size // 2 - 6, DEEP)
        pyxel.rectb(x + half, bottom - size // 2 + 2, size // 3, size // 2 - 6, OCHRE)


def seed_bowl(x: int, bottom: int, scale: int) -> None:
    pyxel.elli(x - 5 * scale, bottom - 3 * scale, 10 * scale, 3 * scale, OCHRE)
    pyxel.rect(x - 4 * scale, bottom - 2 * scale, 8 * scale, 2 * scale, CREAM)
    pyxel.line(x - 4 * scale, bottom - 1, x + 4 * scale - 1, bottom - 1, CLAY)


def perch(x: int, bottom: int, size: int) -> tuple[int, int]:
    return x, bottom - size // 2
