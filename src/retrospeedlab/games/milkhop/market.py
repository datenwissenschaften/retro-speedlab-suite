import pyxel

from retrospeedlab.games.milkhop.cast import HERO, HOPPING, act, clock_face, glint, hops, with_crate
from retrospeedlab.games.milkhop.draw import sprite
from retrospeedlab.games.milkhop.palette import COBBLE, INK, LEAF, MILK, MUSTARD, PLANK, ROOF, ROSE, STONE, WOOD
from retrospeedlab.games.milkhop.screens import town
from retrospeedlab.games.milkhop.stalls import (
    AWNING_Y,
    BOTTLES,
    COUNTER_Y,
    GROUND_Y,
    STALL_WIDTH,
    bunting,
    pigeon,
    stall,
)
from retrospeedlab.games.milkhop.tuning import TILE

STALLS = ((8, ROSE, "CHEESE"), (96, MUSTARD, "DAIRY"), (184, LEAF, "BREAD"))
DAIRY = 1
TOWER_X, TOWER_TOP, FACE = 218, 28, (218, 52)
TOWER_INK = (MILK, STONE, INK)
FRONT_Y, HOP_FRAMES = 182, 20
WALK = (-12, 24, 60, 96, 128, 160, 196, 232, 270)


def tower(minutes: int) -> None:
    pyxel.rect(TOWER_X - 14, TOWER_TOP, 28, AWNING_Y - TOWER_TOP, STONE)
    pyxel.tri(TOWER_X - 18, TOWER_TOP, TOWER_X + 17, TOWER_TOP, TOWER_X, TOWER_TOP - 20, ROOF)
    clock_face(*FACE, 9, minutes, TOWER_INK)


def square(minutes: int, counts: tuple[int, int, int], clock: int) -> None:
    town(0)
    tower(minutes)
    for x in range(0, pyxel.width, TILE):
        sprite("Quay", x, GROUND_Y)
    pyxel.rect(0, GROUND_Y + TILE, pyxel.width, pyxel.height - GROUND_Y - TILE, COBBLE)
    for (x, stripe, kind), count in zip(STALLS, counts, strict=True):
        stall(x, stripe, kind, count, clock)


def closed(clock: int) -> None:
    square(355 + clock // 90, (0, 0, 0), clock)
    for x in (112 + clock // 8 % 30, 146 - clock // 12 % 20):
        pigeon(x, clock)


MARKET_MOVES = with_crate(hops(HOPPING, WALK, FRONT_Y, 10, HOP_FRAMES, 14, HERO), "Crate", HERO)


def bridge_end() -> None:
    pyxel.rect(0, 168, 30, 16, PLANK)
    for plank in range(4, 30, 6):
        pyxel.line(plank, 168, plank, 183, WOOD)
    pyxel.rect(26, 162, 5, 24, STONE)


def stocked(clock: int, stall_x: int) -> int:
    passed = clock - 10 - (stall_x + STALL_WIDTH // 2 - WALK[0]) * HOP_FRAMES // (WALK[1] - WALK[0])
    return max(0, min(BOTTLES, passed // 4))


def opened(clock: int) -> None:
    counts = tuple(stocked(clock, x) for x, _, _ in STALLS)
    square(360, (min(2, counts[0]), counts[DAIRY], min(2, counts[2])), clock)
    bunting(clock)
    bridge_end()
    for move in MARKET_MOVES:
        act(move, clock)
    for index, (x, _, _) in enumerate(STALLS):
        if 0 < counts[index] < BOTTLES:
            glint(x + STALL_WIDTH - 9 - counts[index] * 9, COUNTER_Y - 12, 3)
