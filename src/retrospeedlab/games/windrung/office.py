import pyxel

from retrospeedlab.games.windrung.cast import CLOSE, HERO, balloon, blit
from retrospeedlab.games.windrung.palette import EARTH, NIGHT, STRAW, WHITE
from retrospeedlab.games.windrung.station import (
    WALL_FLOOR,
    WINDOW_HEIGHT,
    WINDOW_WIDTH,
    WINDOW_X,
    WINDOW_Y,
    desk,
    lamp,
    outside,
    walls,
    window_frame,
)

SEATED = (150, WALL_FLOOR - 10)
STOOL_TOP = WALL_FLOOR - 18
SIGH_EVERY = 60
PHOTO = (144, 140)
FLOAT = (WINDOW_X + WINDOW_WIDTH // 2, WINDOW_Y + WINDOW_HEIGHT - 8)


def photo(x: int, y: int) -> None:
    pyxel.rect(x, y, 12, 10, WHITE)
    pyxel.rect(x + 1, y + 1, 10, 8, NIGHT)
    pyxel.circ(x + 6, y + 5, 3, STRAW)
    pyxel.circ(x + 8, y + 4, 2, NIGHT)


def station_room(clock: int, rise: int | None) -> None:
    walls()
    outside(clock)
    if rise is not None:
        pyxel.clip(WINDOW_X, WINDOW_Y, WINDOW_WIDTH, WINDOW_HEIGHT)
        balloon(FLOAT[0], FLOAT[1] + rise, HERO, clock, clock // 10 % 3 == 0)
        pyxel.clip()
    window_frame()
    desk(clock)
    lamp(clock)


def seated(clock: int) -> None:
    pyxel.rect(SEATED[0] - 16, STOOL_TOP, 32, 4, EARTH)
    for leg in (-14, 11):
        pyxel.rect(SEATED[0] + leg, STOOL_TOP + 4, 3, WALL_FLOOR - STOOL_TOP - 4, EARTH)
    sigh = 1 if clock // SIGH_EVERY % 3 == 2 else 0
    blit("Dad sit", SEATED[0], SEATED[1] + sigh, False, CLOSE)
    photo(PHOTO[0], PHOTO[1] + sigh)
