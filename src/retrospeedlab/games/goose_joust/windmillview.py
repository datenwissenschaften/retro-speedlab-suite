import pyxel

from retrospeedlab.games.goose_joust.arenas import Arena
from retrospeedlab.games.goose_joust.draw import band, faded, solid
from retrospeedlab.games.goose_joust.palette import BARK, GOLD, LEAF, MIST, MOSS, RED, SKY, STONE, WATER, WHITE, WOOD
from retrospeedlab.games.goose_joust.pieces import GALE_PERIOD, gale, gale_coming
from retrospeedlab.games.goose_joust.props import cloud, drift, flower, hay, plank
from retrospeedlab.games.goose_joust.trig import UNIT, cosine, sine
from retrospeedlab.games.goose_joust.tuning import ARENA_HEIGHT, ARENA_WIDTH, FLOOR_TOP

HUB_X, HUB_Y = 128, 74
SAIL_LENGTH, SAILS = 50, 4
TOWER_TOP, TOWER_HALF_TOP, TOWER_HALF_FOOT = 58, 16, 26
FAR_HILLS = ((0, 150), (60, 132), (120, 144), (190, 126), (256, 146))
STREAKS = ((12, 30), (70, 64), (150, 44), (200, 100), (30, 118), (110, 160), (220, 152), (180, 20))
STREAK_LENGTH = 18
FLOWERS = (18, 47, 75, 140, 171, 199, 233)
BLUE_HILLS = ((30, 70), (150, 84), (250, 66))


def far_hills() -> None:
    for (x0, y0), (x1, y1) in zip(FAR_HILLS, FAR_HILLS[1:]):
        for x in range(x0, x1):
            top = y0 + (y1 - y0) * (x - x0) // (x1 - x0)
            pyxel.line(x, top, x, FLOOR_TOP, LEAF)
            pyxel.pset(x, top, MOSS)


def tower() -> None:
    for y in range(TOWER_TOP, FLOOR_TOP):
        half = TOWER_HALF_TOP + (TOWER_HALF_FOOT - TOWER_HALF_TOP) * (y - TOWER_TOP) // (FLOOR_TOP - TOWER_TOP)
        pyxel.line(HUB_X - half, y, HUB_X + half, y, WHITE)
        pyxel.pset(HUB_X + half, y, MIST)
        pyxel.pset(HUB_X + half - 1, y, MIST)
    pyxel.tri(HUB_X - 22, TOWER_TOP, HUB_X + 22, TOWER_TOP, HUB_X, TOWER_TOP - 18, RED)
    pyxel.rect(HUB_X - 4, 150, 9, 14, BARK)
    pyxel.circ(HUB_X, 150, 4, BARK)
    pyxel.rect(HUB_X - 3, 100, 7, 8, WATER)


def vane(direction: int) -> None:
    pyxel.line(HUB_X, TOWER_TOP - 18, HUB_X, TOWER_TOP - 26, BARK)
    tip = HUB_X + (8 if direction >= 0 else -8)
    pyxel.line(HUB_X - (tip - HUB_X), TOWER_TOP - 26, tip, TOWER_TOP - 26, BARK)
    pyxel.tri(
        tip, TOWER_TOP - 26, tip - (tip - HUB_X) // 2, TOWER_TOP - 29, tip - (tip - HUB_X) // 2, TOWER_TOP - 23, GOLD
    )


def sails(turn: int) -> None:
    for sail in range(SAILS):
        angle = turn + sail * 256 // SAILS
        tip_x = HUB_X + cosine(angle) * SAIL_LENGTH // UNIT
        tip_y = HUB_Y + sine(angle) * SAIL_LENGTH // UNIT
        side_x, side_y = -sine(angle) * 7 // UNIT, cosine(angle) * 7 // UNIT
        mid_x = HUB_X + cosine(angle) * 12 // UNIT
        mid_y = HUB_Y + sine(angle) * 12 // UNIT
        pyxel.tri(mid_x, mid_y, tip_x, tip_y, tip_x + side_x, tip_y + side_y, MIST)
        pyxel.tri(mid_x, mid_y, mid_x + side_x, mid_y + side_y, tip_x + side_x, tip_y + side_y, MIST)
        pyxel.line(HUB_X, HUB_Y, tip_x, tip_y, BARK)
        pyxel.line(mid_x + side_x, mid_y + side_y, tip_x + side_x, tip_y + side_y, WOOD)
    pyxel.circ(HUB_X, HUB_Y, 4, BARK)
    pyxel.circ(HUB_X, HUB_Y, 2, GOLD)


def streaks(direction: int, time: int, alpha: float) -> None:
    faded(alpha)
    for x, y in STREAKS:
        left = (x + direction * time * 5) % (ARENA_WIDTH + STREAK_LENGTH) - STREAK_LENGTH
        pyxel.line(left, y, left + STREAK_LENGTH, y, WHITE)
        pyxel.line(left + 4, y + 1, left + STREAK_LENGTH - 6, y + 1, SKY)
    solid()


def draw_windmill_back(arena: Arena, time: int) -> None:
    direction = gale(arena, time)
    band(0, 120, SKY, 4)
    band(124, FLOOR_TOP, WHITE, 0)
    for x, top in BLUE_HILLS:
        pyxel.circ(x, FLOOR_TOP, top, MIST)
    for origin, y, size, slowness in ((10, 26, 7, 4), (130, 48, 9, 3), (200, 16, 5, 5)):
        speed = max(1, slowness - 2) if direction else slowness
        cloud(drift(origin + direction * time, time, speed, size), y, size, WHITE)
    far_hills()
    tower()
    vane(direction or 1)
    sails(time * (5 if direction else 1) // 2)
    pyxel.rect(0, FLOOR_TOP, ARENA_WIDTH, ARENA_HEIGHT - FLOOR_TOP, LEAF)
    pyxel.line(0, FLOOR_TOP, ARENA_WIDTH, FLOOR_TOP, MOSS)
    for x in FLOWERS:
        flower(x, FLOOR_TOP + 4 + x % 5)
    for ledge in arena.ledges[1:]:
        if ledge.top > 150:
            hay(ledge)
        else:
            plank(ledge, 0)
    pyxel.rect(0, FLOOR_TOP + 8, ARENA_WIDTH, 1, STONE)


def draw_windmill_front(arena: Arena, time: int) -> None:
    direction = gale(arena, time)
    if direction:
        streaks(direction, time, 0.7)
    elif gale_coming(arena, time):
        streaks(1 if time // GALE_PERIOD % 2 == 0 else -1, time, 0.25)
