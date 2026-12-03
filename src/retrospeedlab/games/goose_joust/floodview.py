import pyxel

from retrospeedlab.games.goose_joust.arenas import Arena
from retrospeedlab.games.goose_joust.draw import band, faded, solid
from retrospeedlab.games.goose_joust.palette import BARK, GOLD, INK, MIST, NIGHT, RED, STONE, WATER, WHITE, WOOD
from retrospeedlab.games.goose_joust.pieces import TIDE_LINE, TIDE_REACH, water_line
from retrospeedlab.games.goose_joust.props import plank, water
from retrospeedlab.games.goose_joust.trig import swing
from retrospeedlab.games.goose_joust.tuning import ARENA_HEIGHT, ARENA_WIDTH

RAIN = tuple((x * 37 % 256, x * 53 % 216) for x in range(28))
RAIN_FALL = 6
FLASH_EVERY, FLASH_FRAMES = 330, 6
BOLT = ((182, 0), (174, 20), (186, 28), (170, 58), (180, 64), (166, 96))
GAUGE_X = 196
SHORE = ((0, 12), (18, 20), (36, 8), (230, 14), (212, 22), (194, 10))
LIGHTHOUSE_X, BEAM_PERIOD, BEAM_REACH = 62, 240, 70
GATE_LEFT, GATE_RIGHT, GATE_TOP = 88, 168, 62


def storm_sky(time: int) -> None:
    band(0, 70, INK, 4)
    band(70, 150, NIGHT, 4)
    pyxel.rect(0, 150, ARENA_WIDTH, ARENA_HEIGHT - 150, NIGHT)
    faded(0.4)
    pyxel.rect(0, 150, ARENA_WIDTH, ARENA_HEIGHT - 150, WATER)
    for x in range(0, ARENA_WIDTH, 22):
        pyxel.circ((x + time // 8) % (ARENA_WIDTH + 30) - 15, 24 + x % 3 * 8, 16, STONE)
    solid()
    if time % FLASH_EVERY < FLASH_FRAMES:
        for start, end in zip(BOLT, BOLT[1:]):
            pyxel.line(*start, *end, WHITE)


def far_shore(time: int) -> None:
    for x, height in SHORE:
        pyxel.rect(x, 150 - height, 18, height, NIGHT)
    pyxel.rect(LIGHTHOUSE_X, 98, 8, 52, WHITE)
    pyxel.rect(LIGHTHOUSE_X, 112, 8, 6, RED)
    pyxel.rect(LIGHTHOUSE_X - 1, 94, 10, 4, GOLD)
    sweep = swing(time, BEAM_PERIOD, BEAM_REACH)
    faded(0.25)
    pyxel.tri(LIGHTHOUSE_X + 4, 96, LIGHTHOUSE_X + 4 + sweep, 84, LIGHTHOUSE_X + 4 + sweep, 108, GOLD)
    solid()


def gate() -> None:
    pyxel.rect(GATE_LEFT, GATE_TOP, GATE_RIGHT - GATE_LEFT, ARENA_HEIGHT - GATE_TOP, BARK)
    for x in range(GATE_LEFT + 6, GATE_RIGHT, 10):
        pyxel.line(x, GATE_TOP + 4, x, ARENA_HEIGHT, WOOD)
    for y in (GATE_TOP + 30, GATE_TOP + 70):
        pyxel.rect(GATE_LEFT, y, GATE_RIGHT - GATE_LEFT, 4, STONE)
        for x in range(GATE_LEFT + 4, GATE_RIGHT, 12):
            pyxel.pset(x, y + 1, MIST)
    pyxel.rect(GATE_LEFT - 8, GATE_TOP - 4, 8, ARENA_HEIGHT, STONE)
    pyxel.rect(GATE_RIGHT, GATE_TOP - 4, 8, ARENA_HEIGHT, STONE)


def gauge(line: int) -> None:
    top = TIDE_LINE - TIDE_REACH - 6
    pyxel.rect(GAUGE_X, top, 5, ARENA_HEIGHT - top, WHITE)
    for y in range(top, ARENA_HEIGHT, 6):
        pyxel.line(GAUGE_X, y, GAUGE_X + 2, y, INK)
    pyxel.rect(GAUGE_X - 2, line - 1, 9, 2, GOLD)


def rain(time: int) -> None:
    faded(0.6)
    for x, y in RAIN:
        top = (y + time * RAIN_FALL) % ARENA_HEIGHT
        left = (x - time * 2) % ARENA_WIDTH
        pyxel.line(left, top, left - 2, top + 6, MIST)
    solid()


def draw_flood_back(arena: Arena, time: int) -> None:
    storm_sky(time)
    far_shore(time)
    gate()
    for ledge in arena.ledges:
        plank(ledge, ARENA_HEIGHT - ledge.top)


def draw_flood_front(arena: Arena, time: int) -> None:
    line = water_line(arena, time)
    if line is None:
        return
    water(line, time, WATER, WHITE)
    gauge(line)
    rain(time)
    if time % FLASH_EVERY < FLASH_FRAMES // 2:
        faded(0.3)
        pyxel.rect(0, 0, ARENA_WIDTH, ARENA_HEIGHT, WHITE)
        solid()
