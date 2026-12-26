import pyxel

from retrospeedlab.games.duskstep.bandview import backdrop
from retrospeedlab.games.duskstep.cast import CLOSE, FLAPS, HERO, PROP, SOCKS, STRIDE, blit, carried, leap
from retrospeedlab.games.duskstep.codes import MIDNIGHT
from retrospeedlab.games.duskstep.draw import sprite, tile
from retrospeedlab.games.duskstep.lodge import BAG_SPOT, BOX_SPOT, LAB_INK, SILL, lodge, shoebox
from retrospeedlab.games.duskstep.palette import INK, MOON, NIGHT, STONE, SUN
from retrospeedlab.games.duskstep.sheet import FONT, spot
from retrospeedlab.games.duskstep.tuning import TILE
from retrospeedlab.games.shared.cutscene import Move
from retrospeedlab.games.shared.font import write
from retrospeedlab.games.shared.lab import FLOOR_Y, WINDOW_HEIGHT, WINDOW_WIDTH, WINDOW_X, WINDOW_Y, draw_bricks

GRAB_BAG, GRAB_BOX, GONE, SHOCK = 34, 70, 108, 40
WINDOW_GAP = (WINDOW_X + WINDOW_WIDTH // 2, WINDOW_Y + 26)
UNDER_BAG, UNDER_BOX = (0, 12), (0, 24)
STREET_LIFT, STREET_FLOOR = 40, 160
LETTER_EVERY, LETTER_FLIGHT, LETTER_DROP_Y, CATCH_AT = 36, 24, 84, (104, 128)


def flight(start: tuple[int, int], end: tuple[int, int], span: tuple[int, int], hop: int) -> Move:
    return Move(FLAPS, 6, start, end, span[0], span[1], hop, start[0] > end[0], HERO)


SWOOP = flight(SILL, BAG_SPOT, (6, GRAB_BAG), -20)
TO_BOX = flight((BAG_SPOT[0], BAG_SPOT[1] - 12), (BOX_SPOT[0] + 8, BOX_SPOT[1] - 22), (GRAB_BAG, GRAB_BOX), 10)
AWAY = flight(TO_BOX.end, WINDOW_GAP, (GRAB_BOX, GONE), 30)
THEFT_MOVES = (
    SWOOP,
    TO_BOX,
    carried(TO_BOX, "Post bag", UNDER_BAG),
    AWAY,
    carried(AWAY, "Post bag", UNDER_BAG),
    carried(AWAY, "Shoebox", UNDER_BOX),
    Move(("Vesper striding",), STRIDE, (176, FLOOR_Y), (176, FLOOR_Y), 0, GRAB_BOX, 0, True, HERO),
    leap((176, FLOOR_Y), (104, FLOOR_Y), (GRAB_BOX, GONE - 8), 50, HERO),
    Move(("Vesper striding",), STRIDE, (104, FLOOR_Y), (104, FLOOR_Y), GONE - 8, 170, 0, True, HERO),
)


def theft(clock: int) -> None:
    lodge(clock, LAB_INK, clock < GRAB_BAG)
    if clock < GRAB_BOX:
        shoebox(*BOX_SPOT, False)
    if clock >= AWAY.finish - 12:
        pane = WINDOW_X + WINDOW_WIDTH // 2 + 2
        pyxel.rect(pane, WINDOW_Y, WINDOW_WIDTH // 2 - 2, WINDOW_HEIGHT, INK)
        pyxel.rect(pane + WINDOW_WIDTH // 2 - 2, WINDOW_Y - 4, 5, WINDOW_HEIGHT + 8, LAB_INK.wood)
    if SHOCK <= clock < GRAB_BOX:
        write(FONT, 172, 118 - clock % 4 // 2, "!", SUN, 2)
    if GRAB_BOX <= clock < GONE:
        for feather in range(3):
            fall = (clock - GRAB_BOX) * (feather + 2) // 3
            pyxel.line(
                BOX_SPOT[0] + feather * 8,
                BOX_SPOT[1] - 30 + fall,
                BOX_SPOT[0] + feather * 8 + 2,
                BOX_SPOT[1] - 29 + fall,
                MOON,
            )


SOCK_MOVES = (Move(SOCKS, 3, (90, STREET_FLOOR), (90, STREET_FLOOR), 0, 170, 0, False, CLOSE),)


def thief(x: int, y: int, clock: int, load: str) -> None:
    pyxel.pal(NIGHT, STONE)
    sprite(FLAPS[clock // 6 % 2], x, y + round(pyxel.sin(clock * 6) * 4))
    pyxel.pal()
    blit(load, x + 8, y + 10 + spot(load).height + round(pyxel.sin(clock * 6) * 4), False, PROP)


def thief_x(clock: int) -> int:
    return 196 + clock // 8


def socks(clock: int) -> None:
    pyxel.cls(NIGHT)
    pyxel.camera(0, -STREET_LIFT)
    backdrop(MIDNIGHT, clock * 2, clock)
    pyxel.camera()
    for x in range(-(clock * 6 % TILE), pyxel.width, TILE):
        tile("Rooftop", x, STREET_FLOOR, True)
    front = 30 - clock * 6
    if front > -90:
        draw_bricks(LAB_INK, front, 40, front + 90, STREET_FLOOR)
        pyxel.rect(front + 34, STREET_FLOOR - 40, 22, 40, INK)
    thief(thief_x(clock), 56, clock, "Post bag")


def trail(clock: int) -> None:
    socks(clock)
    for dropped in range(LETTER_EVERY // 2, clock + 1, LETTER_EVERY):
        since = clock - dropped
        if since >= LETTER_FLIGHT:
            continue
        start = thief_x(dropped) + 8
        x = start + (CATCH_AT[0] - start) * since // LETTER_FLIGHT
        y = LETTER_DROP_Y + (CATCH_AT[1] - LETTER_DROP_Y) * since // LETTER_FLIGHT
        blit("Letter", x, y + round(pyxel.sin(since * 40) * 3), since // 4 % 2 == 1, HERO)
