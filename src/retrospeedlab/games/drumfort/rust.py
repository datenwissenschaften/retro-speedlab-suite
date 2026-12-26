import pyxel

from retrospeedlab.games.drumfort.orchard import GROUND_Y, grass, wall
from retrospeedlab.games.drumfort.palette import (
    BRONZE,
    GOLD,
    LEAF,
    MAROON,
    MOSS,
    ORANGE,
    RUST,
)
from retrospeedlab.games.drumfort.screens import draw_night
from retrospeedlab.games.drumfort.stagehand import HERO, cast
from retrospeedlab.games.shared.cutscene import Move

WALL_TOP = 96
PUDDLE = 70
STREAMS = ((36, 0), (92, 18), (150, 6), (204, 26))
FLOWERS = (16, 60, 118, 176, 236)
CLIMBERS = tuple(
    move
    for x, start in ((120, 70), (200, 96), (64, 120), (168, 146))
    for move in (
        Move(("Nibbler 1", "Nibbler 2"), 6, (x, WALL_TOP - 2), (x - 30, GROUND_Y), start, start + 36, 30, False, HERO),
        Move(
            ("Nibbler 1", "Nibbler 2"),
            6,
            (x - 30, GROUND_Y),
            (x - 130, GROUND_Y),
            start + 36,
            start + 136,
            0,
            False,
            HERO,
        ),
    )
)


def rust_front(clock: int, start: int) -> int:
    return max(0, min(GROUND_Y - WALL_TOP, (clock - start) * 2))


def puddle(clock: int, start: int) -> int:
    return max(0, min(PUDDLE, (clock - start) * 2 - (GROUND_Y - WALL_TOP)))


def stream(x: int, clock: int, start: int) -> None:
    length = rust_front(clock, start)
    if not length:
        return
    pyxel.elli(x - 9, WALL_TOP - 5, 22, 8, RUST)
    for y in range(WALL_TOP, WALL_TOP + length):
        wave = round(pyxel.sin(y * 9 - clock * 6 + x) * 2)
        pyxel.line(x - 6 + wave, y, x + 6 - wave // 2, y, RUST)
        pyxel.pset(x - 6 + wave, y, MAROON)
    pyxel.circ(x, WALL_TOP + length - 1, 3, RUST)
    for y in range(WALL_TOP + clock % 8, WALL_TOP + length, 8):
        pyxel.line(x - 2, y, x - 2, y + 3, ORANGE)
    spread = puddle(clock, start)
    if spread:
        pyxel.elli(x - spread // 2, GROUND_Y - 3, spread + 13, 8, RUST)
        pyxel.line(x - spread // 2 + 4, GROUND_Y - 2, x + spread // 2 + 6, GROUND_Y - 2, ORANGE)


def glow(clock: int) -> None:
    for band, shade in ((40, 0.2), (20, 0.45)):
        pyxel.dither(shade + clock % 20 * 0.004)
        pyxel.rect(0, WALL_TOP - band, pyxel.width, band, RUST)
    pyxel.dither(1.0)


def flower(x: int, rusted: bool) -> None:
    lean = 3 if rusted else 0
    pyxel.line(x, GROUND_Y, x + lean, GROUND_Y - 10 + lean, BRONZE if rusted else LEAF)
    pyxel.circ(x + lean + (1 if rusted else 0), GROUND_Y - 12 + lean, 2, MAROON if rusted else GOLD)


def rust_wall(clock: int) -> None:
    draw_night(clock)
    glow(clock)
    wall(WALL_TOP, GROUND_Y)
    grass(GROUND_Y, LEAF, MOSS)
    for x, start in STREAMS:
        stream(x, clock, start)
    for x in FLOWERS:
        flower(x, any(abs(x - sx - 6) < puddle(clock, start) // 2 + 6 for sx, start in STREAMS))
    cast(CLIMBERS, clock)
