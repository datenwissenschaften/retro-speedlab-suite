import pyxel

from retrospeedlab.games.embercairn.draw import faded, solid
from retrospeedlab.games.embercairn.palette import BONE, FROST, MIST
from retrospeedlab.games.shared.lab import WINDOW_HEIGHT, WINDOW_WIDTH, WINDOW_X, WINDOW_Y, LabInk

FERNS = 9
FERN_REACH = 40
FLAKE_SPEED = 3


def fern(x: int, y: int, length: int, turn: int) -> None:
    tip_x, tip_y = x + pyxel.cos(turn) * length, y + pyxel.sin(turn) * length
    pyxel.line(x, y, tip_x, tip_y, FROST)
    for twig in range(4, length, 5):
        bx, by = x + pyxel.cos(turn) * twig, y + pyxel.sin(turn) * twig
        side = min(4, (length - twig) // 2)
        pyxel.line(bx, by, bx + pyxel.cos(turn - 50) * side, by + pyxel.sin(turn - 50) * side, MIST)
        pyxel.line(bx, by, bx + pyxel.cos(turn + 50) * side, by + pyxel.sin(turn + 50) * side, MIST)


def frost(left: int, top: int, width: int, height: int, grow: float) -> None:
    pyxel.clip(left, top, width, height)
    faded(0.5)
    rim = round(grow * height / 5)
    pyxel.rect(left, top + height - rim, width, rim, FROST)
    pyxel.rect(left, top, width, rim // 2, FROST)
    solid()
    for seed in range(FERNS):
        reach = round(grow * (FERN_REACH // 3 + seed * 7 % (FERN_REACH // 2)))
        x = left + seed * width // (FERNS - 1)
        fern(x, top + height, reach, 250 + seed * 37 % 40)
        fern(x, top, reach * 2 // 3, 70 + seed * 23 % 40)
    for side, turn in ((left, 0), (left + width, 180)):
        for seed in range(3):
            fern(side, top + (seed + 1) * height // 4, round(grow * (10 + seed * 6)), turn + seed * 15 - 15)
    pyxel.clip()


def snow(left: int, top: int, width: int, height: int, clock: int, flakes: int) -> None:
    pyxel.clip(left, top, width, height)
    for flake in range(flakes):
        drift = round(pyxel.sin(clock * 4 + flake * 40) * 3)
        x = left + (flake * 37 + drift) % width
        y = top + (clock * (FLAKE_SPEED + flake % 2) // 2 + flake * 53) % height
        pyxel.pset(x, y, BONE if flake % 3 else MIST)
    pyxel.clip()


def frosted_window(ink: LabInk, grow: float, clock: int) -> None:
    snow(WINDOW_X, WINDOW_Y, WINDOW_WIDTH, WINDOW_HEIGHT, clock, 16)
    frost(WINDOW_X, WINDOW_Y, WINDOW_WIDTH, WINDOW_HEIGHT, grow)
    pyxel.rect(WINDOW_X + WINDOW_WIDTH // 2 - 1, WINDOW_Y, 3, WINDOW_HEIGHT, ink.wood)
    pyxel.rect(WINDOW_X, WINDOW_Y + WINDOW_HEIGHT // 2 - 1, WINDOW_WIDTH, 3, ink.wood)
