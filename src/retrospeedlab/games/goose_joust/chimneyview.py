import pyxel

from retrospeedlab.games.goose_joust.arenas import Arena
from retrospeedlab.games.goose_joust.draw import faded, glow, solid
from retrospeedlab.games.goose_joust.forge import FORGE_X, FORGE_Y, ember_spot, forge_warning, live_embers
from retrospeedlab.games.goose_joust.palette import BARK, BEAK, GOLD, INK, MIST, NIGHT, PLUM, RED, STONE, WHITE
from retrospeedlab.games.goose_joust.pieces import DRAFTS
from retrospeedlab.games.goose_joust.props import roof
from retrospeedlab.games.goose_joust.tuning import ARENA_HEIGHT, ARENA_WIDTH, FLOOR_TOP
from retrospeedlab.games.shared.ram import Memory

STARS = ((14, 20), (40, 46), (66, 14), (92, 36), (150, 22), (172, 52), (204, 12), (236, 38), (120, 58), (28, 80))
MOON_X, MOON_Y = 206, 44
SKYLINE = (
    (0, 120),
    (18, 104),
    (34, 112),
    (58, 96),
    (80, 110),
    (104, 92),
    (132, 106),
    (160, 98),
    (190, 116),
    (218, 100),
    (256, 112),
)
WINDOW_LIGHTS = ((10, 130), (44, 124), (66, 112), (112, 104), (170, 112), (226, 118))
PUFFS = 4
PUFF_RISE = 3
STACK_WIDTH, STACK_TALL = 14, 14


def sky(time: int) -> None:
    pyxel.rect(0, 0, ARENA_WIDTH, ARENA_HEIGHT, NIGHT)
    faded(0.5)
    pyxel.rect(0, 70, ARENA_WIDTH, 60, PLUM)
    solid()
    for index, (x, y) in enumerate(STARS):
        pyxel.pset(x, y, WHITE if (time // 20 + index) % 5 else MIST)
    pyxel.circ(MOON_X, MOON_Y, 11, WHITE)
    pyxel.circ(MOON_X + 5, MOON_Y - 3, 10, NIGHT)


def skyline() -> None:
    for (x0, y0), (x1, _) in zip(SKYLINE, SKYLINE[1:]):
        pyxel.rect(x0, y0, x1 - x0, FLOOR_TOP - y0, INK)
        pyxel.tri(x0, y0, x1, y0, (x0 + x1) // 2, y0 - 8, INK)
    for x, y in WINDOW_LIGHTS:
        pyxel.rect(x, y, 3, 4, GOLD)


def clock_tower(left: int, top: int, width: int, time: int) -> None:
    pyxel.rect(left + 8, top, width - 16, FLOOR_TOP - top, INK)
    pyxel.rect(left, top, width, 6, INK)
    middle = left + width // 2
    pyxel.circ(middle, top + 22, 9, GOLD)
    pyxel.circb(middle, top + 22, 9, BARK)
    pyxel.line(middle, top + 22, middle, top + 16, INK)
    pyxel.line(middle, top + 22, middle + 4 - time // 600 % 9, top + 25, INK)


def house(left: int, top: int, width: int) -> None:
    pyxel.rect(left, top + 3, width, FLOOR_TOP - top, BARK)
    for y in range(top + 6, FLOOR_TOP, 6):
        for x in range(left + (y // 6) % 2 * 4, left + width, 8):
            pyxel.line(x, y, x + 4, y, RED)
    pyxel.rect(left + width // 2 - 3, top + 16, 6, 7, GOLD)


def stack(x: int, top: int, color: int) -> None:
    pyxel.rect(x - 1, top, STACK_WIDTH + 2, 3, STONE)
    pyxel.rect(x, top + 3, STACK_WIDTH, STACK_TALL, color)
    for y in range(top + 5, top + STACK_TALL + 3, 4):
        pyxel.line(x, y, x + STACK_WIDTH - 1, y, INK)


def smoke(x: int, bottom: int, time: int) -> None:
    faded(0.45)
    for puff in range(PUFFS):
        age = (time * PUFF_RISE // 4 + puff * 24) % 96
        pyxel.circ(x + (age // 12) % 3 - 1, bottom - age, 3 + age // 24, MIST)
    solid()


def forge(time: int, frame: int) -> None:
    stack(FORGE_X - STACK_WIDTH // 2, FORGE_Y, STONE)
    hot = forge_warning(time)
    glow(FORGE_X, FORGE_Y, 12 if hot else 6, BEAK if hot else RED, 0.5 if hot and frame // 3 % 2 else 0.25)
    pyxel.rect(FORGE_X - 5, FORGE_Y, 11, 2, GOLD if hot else BEAK)


def draw_chimney_back(arena: Arena, time: int, frame: int) -> None:
    sky(time)
    skyline()
    for ledge in arena.ledges[1:5]:
        house(ledge.left, ledge.top, ledge.width)
        roof(ledge)
    for ledge in arena.ledges[5:7]:
        stack(ledge.left - 1, ledge.top, RED)
        pyxel.rect(ledge.left - 1, ledge.top + STACK_TALL + 3, STACK_WIDTH, FLOOR_TOP, BARK)
        roof(ledge)
    tower = arena.ledges[7]
    clock_tower(tower.left, tower.top, tower.width, time)
    roof(tower)
    for left, width, bottom in DRAFTS:
        smoke(left + width // 2, bottom, time)
    forge(time, frame)
    pyxel.rect(0, FLOOR_TOP + 4, ARENA_WIDTH, ARENA_HEIGHT, STONE)


def draw_embers(ram: Memory) -> None:
    for base in live_embers(ram):
        x, y = ember_spot(ram, base)
        glow(x, y, 5, BEAK, 0.4)
        pyxel.circ(x, y, 2, GOLD)
        pyxel.pset(x, y, WHITE)
        faded(0.5)
        pyxel.pset(x, y + 4, RED)
        pyxel.pset(x - 1, y + 7, RED)
        solid()


def draw_chimney_front(ram: Memory) -> None:
    draw_embers(ram)
