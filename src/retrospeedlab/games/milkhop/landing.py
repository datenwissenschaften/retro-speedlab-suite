import pyxel

from retrospeedlab.games.milkhop.cast import HERO, act, note, still, with_crate
from retrospeedlab.games.milkhop.dairy import LAB_INK
from retrospeedlab.games.milkhop.palette import CANAL, GRASS, INK, LEAF, MUSTARD, PLANK, WOOD
from retrospeedlab.games.shared.cutscene import Move
from retrospeedlab.games.shared.lab import (
    draw_bricks,
)

STEP_WIDTH, STEP_HEIGHT, STEPS, STAIR_LEFT, STAIR_FOOT = 22, 9, 8, 24, 180
LANDING_Y = STAIR_FOOT - STEPS * STEP_HEIGHT
DOOR = (214, LANDING_Y - 38, 32)
# The motif plays from the first quarter on: a quarter is 24 frames at T150.
CLINKS = (24, 48, 60, 72, 96, 108, 120, 144, 156, 168)
HOP, RAIL = 12, 24
PAINTING = (70, 60, 34, 24)
SPOTS = (
    (14, STAIR_FOOT),
    *(
        (STAIR_LEFT + STEP_WIDTH * step + STEP_WIDTH // 2, STAIR_FOOT - STEP_HEIGHT * (step + 1))
        for step in range(STEPS)
    ),
    (DOOR[0] - 8, LANDING_Y),
)
LEAVES = (*CLINKS[1:], 256)
CLIMB = (
    *with_crate(
        tuple(
            Move(("Mila hopping",), 4, start, end, landed - HOP, landed, 12, False, HERO)
            for start, end, landed in zip(((-16, STAIR_FOOT), *SPOTS[:-1]), SPOTS, CLINKS, strict=True)
        ),
        "Empty crate",
        HERO,
    ),
    *with_crate(
        tuple(still(("Mila",), at, (landed, after - HOP), HERO) for at, landed, after in zip(SPOTS, CLINKS, LEAVES)),
        "Empty crate",
        HERO,
    ),
)


def painting() -> None:
    left, top, width, height = PAINTING
    pyxel.rect(left - 2, top - 2, width + 4, height + 4, WOOD)
    pyxel.rect(left, top, width, height, CANAL)
    pyxel.clip(left, top, width, height)
    pyxel.elli(left - 6, top + height - 8, width // 2 + 10, 16, LEAF)
    pyxel.elli(left + width // 3, top + height - 6, width, 14, GRASS)
    pyxel.circ(left + width - 7, top + 6, 3, MUSTARD)
    pyxel.clip()


def stairwell(clock: int) -> None:
    draw_bricks(LAB_INK, 0, 0, pyxel.width, STAIR_FOOT)
    painting()
    pyxel.rect(0, STAIR_FOOT, pyxel.width, pyxel.height - STAIR_FOOT, PLANK)
    for step in range(STEPS):
        left, top = STAIR_LEFT + STEP_WIDTH * step, STAIR_FOOT - STEP_HEIGHT * (step + 1)
        pyxel.rect(left, top, pyxel.width - left, STEP_HEIGHT * (step + 1), WOOD)
        pyxel.line(left, top, pyxel.width, top, PLANK)
    x, top, width = DOOR
    pyxel.rect(x - 3, top - 3, width + 6, LANDING_Y - top + 3, INK)
    pyxel.rect(x, top, width, LANDING_Y - top, WOOD)
    pyxel.rectb(x + 5, top + 5, width - 10, 12, PLANK)
    pyxel.circ(x + 6, top + 22, 2, MUSTARD)
    glow = 1.0 if clock >= CLINKS[-1] else 0.5
    pyxel.dither(glow)
    pyxel.line(x, LANDING_Y - 1, x + width - 1, LANDING_Y - 1, MUSTARD)
    pyxel.dither(1.0)
    for post in range(STEPS):
        x, y = STAIR_LEFT + STEP_WIDTH * post + 4, STAIR_FOOT - STEP_HEIGHT * (post + 1)
        pyxel.line(x, y, x, y - RAIL, MUSTARD)
    rail_end = STAIR_LEFT + STEP_WIDTH * (STEPS - 1) + 4
    pyxel.line(STAIR_LEFT + 4, STAIR_FOOT - STEP_HEIGHT - RAIL, rail_end, LANDING_Y - RAIL, MUSTARD)


def climb(clock: int) -> None:
    stairwell(clock)
    for move in CLIMB:
        act(move, clock)
    for landed, (x, y) in zip(CLINKS, SPOTS, strict=True):
        if 0 <= clock - landed < 30:
            note(x + 22, y - 50 - (clock - landed))
