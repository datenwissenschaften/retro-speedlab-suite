import pyxel

from retrospeedlab.games.drumfort.orchard import GROUND_Y, bush, dawn, grass, nest, nest_rim, tree
from retrospeedlab.games.drumfort.palette import (
    GOLD,
    LEAF,
    MOSS,
)
from retrospeedlab.games.drumfort.sheet import FONT
from retrospeedlab.games.drumfort.stagehand import CLOSE, HERO, blit, cast, hearts, notes, stand, walk
from retrospeedlab.games.shared.cutscene import Move
from retrospeedlab.games.shared.font import write

NEST_X, NEST_WIDTH, PIM_X, BUSH_X = 144, 110, 72, 230
SITS, SINKS, RUSTLES = 110, 150, 96
HOGLETS_OUT, BRISTLE_OUT, ROLLS, CAUGHT = 10, 110, 140, 176
LONELY = (
    walk(("Pim 1", "Pim 2"), (-20, GROUND_Y), (PIM_X, GROUND_Y), (0, 80)),
    stand(("Pim 1",), (PIM_X, GROUND_Y), (80, SITS), CLOSE),
    stand(("Pim sit",), (PIM_X, GROUND_Y), (SITS, SINKS), CLOSE),
    stand(("Pim sit low",), (PIM_X, GROUND_Y), (SINKS, 255), CLOSE),
)
HOGLETS = tuple(
    Move(
        ("Hoglet 1", "Hoglet 2"),
        4,
        (BUSH_X, GROUND_Y - 2),
        (NEST_X - 40 + index * 24, GROUND_Y - 5),
        HOGLETS_OUT + index * 22,
        HOGLETS_OUT + index * 22 + 40,
        0,
        True,
        CLOSE,
    )
    for index in range(4)
)
REUNION = (
    Move(("Bristle 2", "Bristle 1"), 6, (270, GROUND_Y), (212, GROUND_Y), BRISTLE_OUT, ROLLS - 6, 0, True, CLOSE),
    stand(("Bristle 1",), (212, GROUND_Y), (ROLLS - 6, 255), CLOSE),
    Move(("Apple",), 4, (186, GROUND_Y - 1), (PIM_X + 20, GROUND_Y - 1), ROLLS, CAUGHT, 8, False, HERO),
    stand(("Pim sit",), (PIM_X, GROUND_Y), (0, CAUGHT), CLOSE),
    stand(("Pim 2",), (PIM_X, GROUND_Y), (CAUGHT, 255), CLOSE),
)


def morning(clock: int) -> None:
    dawn(min(52, clock // 12))
    grass(GROUND_Y, LEAF, MOSS)
    tree(28, clock)
    nest(NEST_X, NEST_WIDTH)


def empty_nest(clock: int) -> None:
    morning(clock)
    nest_rim(NEST_X, NEST_WIDTH)
    bush(BUSH_X, 0)
    leaf = clock % 200
    pyxel.rect(NEST_X - 30 + round(pyxel.sin(leaf * 5) * 10), 60 + leaf // 2, 3, 2, GOLD)
    cast(LONELY, clock)


def soft_tune(clock: int) -> None:
    morning(clock + 200)
    nest_rim(NEST_X, NEST_WIDTH)
    bush(BUSH_X, clock // 5 % 2 * 2 if clock >= RUSTLES else 0)
    blit(f"Pim sit tune {clock // 20 % 2 + 1}", PIM_X, GROUND_Y, False, CLOSE)
    notes(PIM_X + 14, GROUND_Y - 56, clock, 30)
    if clock >= RUSTLES + 30 and clock // 10 % 3 == 0:
        pyxel.rect(BUSH_X + clock % 7 * 3 - 9, GROUND_Y - 44 - clock % 5, 3, 2, LEAF)


def reunion(clock: int) -> None:
    morning(clock + 390)
    bush(BUSH_X, 1 if clock < BRISTLE_OUT + 20 and clock // 4 % 2 else 0)
    for index, hoglet in enumerate(HOGLETS):
        x, y = hoglet.end
        if clock >= hoglet.finish:
            blit("Hoglet 1", x, y, True, CLOSE)
            if clock < hoglet.finish + 30:
                write(FONT, x - 4, GROUND_Y - 38, str(index + 1), GOLD, 2)
    cast(HOGLETS, clock)
    nest_rim(NEST_X, NEST_WIDTH)
    cast(REUNION, clock)
    if clock >= CAUGHT:
        blit("Apple", PIM_X + 14, GROUND_Y - 22, False, HERO)
        hearts(PIM_X + 24, GROUND_Y - 56, clock - CAUGHT)
