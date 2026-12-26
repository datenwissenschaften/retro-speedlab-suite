import pyxel

from retrospeedlab.games.milkhop.cast import CLOSE, HERO, HOPPING, STANDING, act, blit, hops, still, with_crate
from retrospeedlab.games.milkhop.home import FLOOR, MORNING_SKY
from retrospeedlab.games.milkhop.lounge import DOOR_LEFT, dad, door, parlour
from retrospeedlab.games.shared.cutscene import Move

MILA_X, ARRIVED, SET_DOWN, GRINS, GIVES, CAPPED = 196, 36, 56, 64, 100, 130


CAP_ARC = Move(("Cap",), 4, (104, 118), (MILA_X + 2, 128), GIVES, CAPPED, 26, False, CLOSE)


CAP_MOVES = (
    *with_crate(hops(HOPPING, (DOOR_LEFT + 17, 214, MILA_X), FLOOR, 0, ARRIVED // 2, 12, CLOSE), "Empty crate", HERO),
    *with_crate((still(STANDING, (MILA_X, FLOOR), (ARRIVED, SET_DOWN - 16), CLOSE),), "Empty crate", HERO),
    still(STANDING, (MILA_X, FLOOR), (SET_DOWN - 16, CAPPED), CLOSE),
    Move(("Empty crate",), 4, (MILA_X, FLOOR - 59), (236, FLOOR), SET_DOWN - 16, SET_DOWN, 6, False, HERO),
    *hops(("Mila capped hop",), (MILA_X, MILA_X), FLOOR, CAPPED + 10, 24, 14, CLOSE),
    still(("Mila capped",), (MILA_X, FLOOR), (CAPPED, CAPPED + 10), CLOSE),
    still(("Mila capped",), (MILA_X, FLOOR), (CAPPED + 34, 255), CLOSE),
)


def hearts(clock: int) -> None:
    for beat in range(3):
        rise = clock - CAPPED - 10 - beat * 14
        if 0 < rise < 60:
            blit("Heart", 150 + round(pyxel.sin(rise * 8) * 4), 120 - rise, False, HERO)


def cap(clock: int) -> None:
    parlour(MORNING_SKY, 372, clock)
    door(True)
    dad("Dad" if clock < GRINS else "Dad grin" if clock < GIVES else "Dad given", 0)
    for move in CAP_MOVES:
        act(move, clock)
    if clock >= SET_DOWN:
        blit("Empty crate", 236, FLOOR, False, HERO)
    act(CAP_ARC, clock)
    hearts(clock)
