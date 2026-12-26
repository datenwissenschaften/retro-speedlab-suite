import pyxel

from retrospeedlab.games.milkhop.cast import HERO, STANDING, act, clock_face, hops, still, with_crate
from retrospeedlab.games.milkhop.draw import sprite, water
from retrospeedlab.games.milkhop.palette import CANAL, COBBLE, INK, LEAF, MILK, MUSTARD, NIGHT, PLANK, ROSE, STONE, WOOD
from retrospeedlab.games.milkhop.sheet import FONT
from retrospeedlab.games.milkhop.tuning import TILE
from retrospeedlab.games.shared.cutscene import Move
from retrospeedlab.games.shared.font import write

FAR_BANK, NEAR_BANK, BANK_DEPTH = 48, 150, 24
SPAN_LEFT, SPAN_WIDTH = 112, 32
WATER_TOP = FAR_BANK + BANK_DEPTH - 8
HALF_SPAN = (NEAR_BANK - WATER_TOP + 1) // 2
RAISED, LOWERS, LOWERED = 96, 96, 136
FOOT = (184, 186)
STALL_COLORS = (ROSE, MUSTARD, LEAF, ROSE, MUSTARD)
BRIDGE_MOVES = (
    Move(("Barge",), 4, (-40, NEAR_BANK - 26), (300, NEAR_BANK - 26), 0, RAISED, 0, False, 1),
    *with_crate(hops(STANDING, (FOOT[0],) * 8, FOOT[1], 0, 19, 4, HERO), "Crate", HERO),
    *with_crate((still(("Mila winding up",), FOOT, (133, 170), HERO),), "Crate", HERO),
    *with_crate(hops(STANDING, (FOOT[0], FOOT[0], FOOT[0] - 24), FOOT[1], 170, 15, 10, HERO), "Crate", HERO),
)


def far_bank() -> None:
    pyxel.rect(0, 0, pyxel.width, FAR_BANK, NIGHT)
    pyxel.rect(0, FAR_BANK - 14, pyxel.width, 14, CANAL)
    for x in range(0, pyxel.width, TILE):
        sprite("Quay", x, FAR_BANK)
    for index, x in enumerate(range(8, pyxel.width, 50)):
        if SPAN_LEFT - 30 < x < SPAN_LEFT + SPAN_WIDTH:
            continue
        for stripe in range(0, 32, 8):
            pyxel.rect(x + stripe, FAR_BANK - 6, 8, 8, STALL_COLORS[index] if stripe // 8 % 2 else MILK)
        pyxel.rect(x + 2, FAR_BANK + 2, 28, 8, WOOD)
    pyxel.rect(196, 4, 20, FAR_BANK - 8, STONE)
    clock_face(206, 16, 7, 355, (MILK, STONE, INK))
    write(FONT, 8, 6, "MARKET", MUSTARD, 1)


def reach(clock: int) -> int:
    if clock < LOWERS:
        return 4
    return 4 + (HALF_SPAN - 4) * min(clock - LOWERS, LOWERED - LOWERS) // (LOWERED - LOWERS)


def leaf(top: int, length: int, hinge_top: bool) -> None:
    y = top if hinge_top else top - length
    pyxel.rect(SPAN_LEFT, y, SPAN_WIDTH, length, PLANK)
    for plank in range(y + 3, y + length, 4):
        pyxel.line(SPAN_LEFT, plank, SPAN_LEFT + SPAN_WIDTH - 1, plank, WOOD)
    pyxel.rectb(SPAN_LEFT, y, SPAN_WIDTH, length, INK)


def drawbridge(clock: int) -> None:
    far_bank()
    water(WATER_TOP, NEAR_BANK - WATER_TOP, clock // 2)
    for x in range(0, pyxel.width, TILE):
        sprite("Quay", x, NEAR_BANK)
    pyxel.rect(0, NEAR_BANK + TILE, pyxel.width, pyxel.height - NEAR_BANK - TILE, COBBLE)
    length = reach(clock)
    for x in (SPAN_LEFT - 8, SPAN_LEFT + SPAN_WIDTH):
        pyxel.rect(x, FAR_BANK + 4, 8, NEAR_BANK - FAR_BANK + 8, STONE)
        pyxel.rect(x, FAR_BANK, 8, 4, INK)
    for move in BRIDGE_MOVES[:1]:
        act(move, clock)
    leaf(WATER_TOP, length, True)
    leaf(NEAR_BANK, length, False)
    for move in BRIDGE_MOVES[1:]:
        act(move, clock)
    if clock < LOWERED and clock // 8 % 2:
        write(FONT, FOOT[0] + 22, FOOT[1] - 74, "!", ROSE, 2)
