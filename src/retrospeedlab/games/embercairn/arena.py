import pyxel

from retrospeedlab.games.embercairn import layout as at
from retrospeedlab.games.embercairn.draw import faded, glow, recolor, solid, solid_tile, sprite
from retrospeedlab.games.embercairn.palette import BONE, DUSK, EMBER, FLAME, INK
from retrospeedlab.games.embercairn.plans import NightPlan
from retrospeedlab.games.embercairn.ring import UNIT, cosine, flame_points, full_fuel, lit, ring_radius, sine
from retrospeedlab.games.embercairn.sheet import SCENERY_NAMES, spot
from retrospeedlab.games.embercairn.themes import THEMES
from retrospeedlab.games.embercairn.tuning import ARENA_HEIGHT, ARENA_WIDTH, LOW_FUEL, TILE
from retrospeedlab.games.shared.ram import Memory, word

HALF = 8
TUFTED_EVERY = 5
FUEL_WIDTH = 16
TRAIL = (6, 12)
RING_DOTS = 32
FLICKER_EVERY = 4


def draw_ground(theme: int, top: int) -> None:
    recolor(THEMES[theme].ground)
    for row in range(ARENA_HEIGHT // TILE):
        for column in range(ARENA_WIDTH // TILE):
            name = "Ground tufted" if (column * 7 + row * 13) % TUFTED_EVERY == 0 else "Ground"
            solid_tile(name, column * TILE, top + row * TILE)
    pyxel.pal()


def draw_scenery(plan: NightPlan, top: int) -> None:
    recolor(THEMES[plan.theme].ground)
    for item in plan.scenery:
        name = SCENERY_NAMES[item.kind]
        sprite(name, item.x - HALF, top + item.y - spot(name).height + HALF, False)
    pyxel.pal()


def draw_hearth(plan: NightPlan, frame: int, top: int) -> None:
    x, y = plan.hearth
    pulse = frame // 8 % 3
    glow(x, top + y, 26 + pulse, EMBER, 0.06)
    glow(x, top + y, 16 + pulse, FLAME, 0.1)
    sprite("Hearth", x - HALF, top + y - HALF - 2, frame // 10 % 2 == 1)


def draw_cold(ram: Memory, top: int) -> None:
    for slot in range(at.COLD_SLOTS):
        x, y = ram[at.COLD + slot * 2], ram[at.COLD + slot * 2 + 1]
        if x:
            sprite("Cold cairn", x - HALF, top + y - HALF - 4, False)


def draw_ring_path(x: int, y: int, radius: int, top: int, color: int) -> None:
    for dot in range(RING_DOTS):
        turn = dot * 256 // RING_DOTS
        pyxel.pset(x + cosine(turn) * radius // UNIT, top + y + sine(turn) * radius // UNIT, color)


def draw_flame(x: int, y: int, frame: int) -> None:
    glow(x, y, 6, EMBER, 0.25)
    pyxel.circ(x, y, 3 + frame // 3 % 2, EMBER)
    pyxel.circ(x, y - 1, 2, FLAME)
    pyxel.pset(x, y - 1, BONE)


def draw_trails(ram: Memory, top: int) -> None:
    angle = ram[at.RING_ANGLE]
    radius, count = ring_radius(ram), len(flame_points(ram))
    for back in TRAIL:
        faded(0.35 if back == TRAIL[0] else 0.18)
        for index in range(count):
            turn = angle - back + index * 256 // count
            fx, fy = ram[at.CAIRN_X] + cosine(turn) * radius // UNIT, ram[at.CAIRN_Y] + sine(turn) * radius // UNIT
            pyxel.circ(fx, top + fy, 2, EMBER)
    solid()


def draw_cairn(ram: Memory, frame: int, top: int) -> None:
    if not lit(ram):
        return
    x, y, fuel = ram[at.CAIRN_X], ram[at.CAIRN_Y], word(ram, at.CAIRN_FUEL)
    low = fuel < LOW_FUEL and frame // FLICKER_EVERY % 2 == 0
    draw_ring_path(x, y, ring_radius(ram), top, DUSK if low else EMBER)
    glow(x, top + y, 10, FLAME, 0.12)
    sprite("Cairn", x - HALF, top + y - HALF - 4, False)
    width = max(1, FUEL_WIDTH * fuel // full_fuel(ram))
    pyxel.rect(x - FUEL_WIDTH // 2, top + y + 7, FUEL_WIDTH, 2, INK)
    pyxel.rect(x - FUEL_WIDTH // 2, top + y + 7, width, 2, EMBER if low else FLAME)


def draw_flames(ram: Memory, frame: int, top: int) -> None:
    if not lit(ram):
        return
    draw_trails(ram, top)
    for fx, fy in flame_points(ram):
        draw_flame(fx, top + fy, frame)
