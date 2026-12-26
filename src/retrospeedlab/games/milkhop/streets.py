import pyxel

from retrospeedlab.games.milkhop.cast import HERO, HOPPING, STANDING, act, blit, clock_face, hops, still, with_crate
from retrospeedlab.games.milkhop.draw import sprite, water
from retrospeedlab.games.milkhop.palette import BRICK, CANAL, COBBLE, INK, MILK, MUSTARD, NIGHT, ROOF, ROSE, STONE, WOOD
from retrospeedlab.games.milkhop.screens import town
from retrospeedlab.games.milkhop.sheet import FONT
from retrospeedlab.games.milkhop.tuning import TILE
from retrospeedlab.games.shared.cutscene import Move
from retrospeedlab.games.shared.font import write

QUAY_FOOT, GROUND_Y = 162, 166
BIG_HOP, LANDS, WOBBLE = 80, 136, 158
POGO_MOVES = (
    *with_crate(hops(HOPPING, (-16, 30, 76, 122), QUAY_FOOT, 0, 30, 24, HERO), "Crate", HERO),
    *with_crate(hops(HOPPING, (122, 122), QUAY_FOOT, BIG_HOP, LANDS - BIG_HOP, 70, HERO), "Crate", HERO),
    *with_crate(hops(STANDING, (122, 119, 125, 122), QUAY_FOOT, LANDS, 7, 2, HERO), "Crate", HERO),
    *with_crate(hops(HOPPING, (122, 170, 218, 270), QUAY_FOOT, WOBBLE, 10, 20, HERO), "Crate", HERO),
)
STRAY = Move(("Bottle",), 4, (126, 70), (126, 72), 94, 130, 44, False, HERO)


def pogo(clock: int) -> None:
    town(clock)
    for x in range(0, pyxel.width, TILE):
        sprite("Quay", x, GROUND_Y)
    pyxel.rect(0, GROUND_Y + TILE, pyxel.width, pyxel.height - GROUND_Y - TILE, COBBLE)
    for move in POGO_MOVES:
        act(move, clock)
    act(STRAY, clock)
    if BIG_HOP + 20 <= clock < LANDS:
        write(FONT, 140, 44, "!", ROSE, 2)


SKY, LANE, PATH, CANAL_TOP = 40, 32, 104, 136
TRAM_PASS, STARTLED, FLEES = (0, 60), 92, 100
MILA_X = 128
TOWPATH, LANES = PATH + LANE, (PATH, PATH - LANE, SKY, SKY - LANE)
SWAN_SPOT = (166, TOWPATH)
CANAL_MOVES = (
    *hops(STANDING, (MILA_X,) * 5, TOWPATH, 0, 23, 4, HERO),
    still(STANDING, (MILA_X, TOWPATH), (92, FLEES), HERO),
    *(
        Move(HOPPING, 4, (MILA_X, start), (MILA_X - 10, end), FLEES + step * 14, FLEES + step * 14 + 14, 14, True, HERO)
        for step, (start, end) in enumerate(zip((TOWPATH, *LANES), LANES))
    ),
    Move(("Tram",), 4, (-60, PATH), (330, PATH), *TRAM_PASS, 0, False, HERO),
    Move(("Tram",), 4, (330, PATH - LANE), (-60, PATH - LANE), 150, 210, 0, True, HERO),
    Move(("Swan",), 12, (290, 186), (178, 186), 0, 80, 0, True, HERO),
    Move(("Swan",), 12, (178, 186), SWAN_SPOT, 80, STARTLED, 20, True, HERO),
)


def skyline() -> None:
    pyxel.rect(0, 0, pyxel.width, SKY, NIGHT)
    pyxel.rect(0, SKY - 12, pyxel.width, 12, CANAL)
    for x in range(0, pyxel.width, 26):
        height = 12 + x * 7 % 14
        pyxel.rect(x, SKY - height, 22, height, (BRICK, ROOF, WOOD)[x // 26 % 3])
        pyxel.tri(x, SKY - height, x + 21, SKY - height, x + 11, SKY - height - 6, ROOF)
        for window in (x + 5, x + 14):
            pyxel.rect(window, SKY - height + 4, 3, 4, MUSTARD)
    pyxel.rect(200, 4, 22, SKY - 4, STONE)
    clock_face(211, 16, 7, 356, (MILK, STONE, INK))


def hiss(clock: int) -> None:
    if not STARTLED <= clock < 160:
        return
    flap = clock // 4 % 2
    blit("Swan", *SWAN_SPOT, flap == 0, HERO)
    for line in range(3):
        reach = 6 + (clock + line * 3) % 9
        pyxel.line(146 - reach, 106 + line * 5, 150 - reach // 2, 106 + line * 5, MILK)


def canal(clock: int) -> None:
    skyline()
    for row, top in enumerate((SKY, SKY + LANE, PATH)):
        for x in range(0, pyxel.width, TILE * HERO):
            blit("Towpath" if row == 2 else "Road", x + TILE, top + LANE, False, HERO)
    water(CANAL_TOP, 32, clock // 2)
    water(CANAL_TOP + 32, pyxel.height - CANAL_TOP - 32, clock // 2 + 9)
    for move in CANAL_MOVES:
        act(move, clock)
    if clock >= 160:
        blit("Swan", *SWAN_SPOT, clock // 20 % 2 == 0, HERO)
    hiss(clock)
    if STARTLED <= clock < FLEES + 10:
        write(FONT, MILA_X - 4, PATH - 30, "!", MUSTARD, 2)
