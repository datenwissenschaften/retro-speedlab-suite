import pyxel

from retrospeedlab.games.drumfort.orchard import GROUND_Y, fireflies, grass, nest, nest_rim, tree, wall
from retrospeedlab.games.drumfort.palette import (
    BRONZE,
    CREAM,
    GOLD,
    INK,
    LEAF,
    MOSS,
    PLUM,
    STEEL,
)
from retrospeedlab.games.drumfort.screens import draw_night
from retrospeedlab.games.drumfort.sheet import FONT
from retrospeedlab.games.drumfort.stagehand import CLOSE, blit, cast, hearts, notes, stand
from retrospeedlab.games.shared.cutscene import Move
from retrospeedlab.games.shared.font import write

NEST_X, NAP_BREATH = 128, 40
BUCKET_TOP = GROUND_Y - 18
SNORES = ((112, 0), (148, 1), (176, 2), (196, 3))
SAUCER_X, LAPS = 150, 112
SERENADE = (
    stand(("Pim sit tune 1", "Pim sit tune 2"), (56, BUCKET_TOP + 6), (0, 255), CLOSE),
    Move(("Bristle 2", "Bristle 1"), 6, (300, GROUND_Y), (SAUCER_X + 34, GROUND_Y), 30, LAPS, 0, True, CLOSE),
    stand(("Bristle 1", "Bristle 2"), (SAUCER_X + 34, GROUND_Y), (LAPS, 255), CLOSE),
)


def crate(x: int) -> None:
    pyxel.rect(x - 15, BUCKET_TOP, 31, GROUND_Y - BUCKET_TOP, BRONZE)
    pyxel.rectb(x - 15, BUCKET_TOP, 31, GROUND_Y - BUCKET_TOP, INK)
    pyxel.line(x - 14, BUCKET_TOP + 1, x + 14, BUCKET_TOP + 1, GOLD)
    pyxel.line(x - 14, BUCKET_TOP + 1, x + 14, GROUND_Y - 2, INK)
    pyxel.line(x - 14, BUCKET_TOP + 9, x + 14, BUCKET_TOP + 9, INK)


def serenade(clock: int) -> None:
    draw_night(clock)
    wall(118, GROUND_Y)
    grass(GROUND_Y, LEAF, MOSS)
    tree(236, clock)
    crate(56)
    pyxel.elli(SAUCER_X - 18, GROUND_Y - 6, 36, 9, STEEL)
    pyxel.elli(SAUCER_X - 14, GROUND_Y - 5, 28, 5, CREAM)
    if clock >= LAPS and clock // 8 % 2:
        pyxel.line(SAUCER_X + 4, GROUND_Y - 3, SAUCER_X + 8, GROUND_Y - 3, STEEL)
    cast(SERENADE, clock)
    notes(72, 108, clock, 22)
    hearts(SAUCER_X + 30, GROUND_Y - 40, clock - LAPS - 30)


def hoglets(clock: int) -> None:
    draw_night(clock)
    pyxel.dither(0.25)
    pyxel.elli(NEST_X - 120, GROUND_Y - 60, 240, 100, PLUM)
    pyxel.dither(1.0)
    grass(GROUND_Y, LEAF, MOSS)
    nest(NEST_X, 232)
    breath = clock // NAP_BREATH % 2
    blit("Bristle asleep", 48, GROUND_Y - 4 + breath, False, CLOSE + 1)
    for index in range(4):
        x = 104 + index * 36
        blit("Hoglet asleep", x, GROUND_Y - 5 + (clock // NAP_BREATH + index) % 2, False, CLOSE + 1)
    nest_rim(NEST_X, 232)
    for start, column in SNORES:
        rise = (clock + start) % 90
        write(FONT, 56 + column * 36 + rise // 8, GROUND_Y - 44 - rise // 2, "Z", CREAM, 1 + column % 2)
    fireflies(clock)
