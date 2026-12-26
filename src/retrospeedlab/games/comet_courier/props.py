from dataclasses import replace

import pyxel

from retrospeedlab.games.comet_courier.palette import (
    BLACK,
    BLUE,
    BROWN,
    CLEAR_KEY,
    COMET,
    DUSK,
    EMBER,
    GOLD,
    GREEN,
    NIGHT,
    RED,
    ROSE,
    SKIN,
    SLATE,
    STEEL,
    VIOLET,
    WHITE,
)
from retrospeedlab.games.comet_courier.sheet import FONT, spot
from retrospeedlab.games.comet_courier.themes import THEMES
from retrospeedlab.games.shared.font import text_width, write
from retrospeedlab.games.shared.lab import FLOOR_Y, LabInk, draw_bricks, draw_pipe, draw_steam

LAB_INK = LabInk(FONT, BLACK, BROWN, NIGHT, GOLD, EMBER, WHITE, STEEL, NIGHT, GOLD, DUSK)
FORGE_INK = LabInk(FONT, BLACK, BROWN, BLACK, GOLD, RED, WHITE, SLATE, NIGHT, GOLD, DUSK)
DAWN_INK = replace(LAB_INK, sky=DUSK)
SOOT_INK = LabInk(FONT, BLACK, DUSK, BLACK, GOLD, RED, WHITE, SLATE, NIGHT, GOLD, DUSK)
HOUSE_INK = LabInk(FONT, BLACK, ROSE, DUSK, GOLD, VIOLET, WHITE, STEEL, NIGHT, GOLD, BROWN)
STREET_Y = 168
NIGHTSTAND_X, NIGHTSTAND_TOP, NIGHTSTAND_WIDTH = 100, 146, 46
RAIL_START, RAIL_END = (0, 48), (204, 148)
STEPS = 10
RACK_X, RACK_Y = 200, 64
FURNACE_X, FURNACE_TOP, FURNACE_RIGHT = 128, 64, 252
MOUTH_X, MOUTH_Y, MOUTH_WIDTH, MOUTH_HEIGHT = 150, 104, 84, 64
HOUSE_LEFT, HOUSE_TOP = 112, 64
HOUSE_DOOR_X, HOUSE_DOOR_Y, HOUSE_DOOR_WIDTH = 172, 112, 32
SILHOUETTE = tuple(range(16))
EYES = (RED, GOLD, WHITE)
HOT_RINGS, COLD_RINGS = (RED, EMBER, GOLD), (DUSK, SLATE, DUSK)
HALF = 0.5
FLAME_XS = (160, 174, 188, 202, 216)
WORKS_BANK, BRIDGE_Y = 64, STREET_Y - 2
WORKS_LEFT, WORKS_RIGHT, WORKS_TOP = 84, 180, 96
WORKS_STACKS, STACK_TOP = (98, 146), 48
WORKS_SIGN = "FORGE WORKS"
GATE_WIDTH, GATE_TOP = 20, 150
COTTAGE_LEFT, COTTAGE_TOP, COTTAGE_WIDTH = 204, 136, 44


def bed() -> None:
    pyxel.rect(12, 124, 7, FLOOR_Y - 124, BROWN)
    pyxel.circ(15, 123, 3, GOLD)
    pyxel.rect(90, 138, 6, FLOOR_Y - 138, BROWN)
    pyxel.circ(93, 137, 2, GOLD)
    pyxel.rect(19, 148, 71, 8, WHITE)
    pyxel.line(19, 155, 89, 155, STEEL)
    pyxel.rect(19, 156, 71, 4, BROWN)
    pyxel.rect(20, 140, 18, 9, WHITE)
    pyxel.line(21, 148, 36, 148, STEEL)


def blanket() -> None:
    pyxel.rect(38, 137, 52, 19, BLUE)
    pyxel.line(38, 137, 89, 137, WHITE)
    pyxel.line(38, 144, 89, 144, COMET)
    pyxel.line(38, 155, 89, 155, NIGHT)


def nightstand() -> None:
    right = NIGHTSTAND_X + NIGHTSTAND_WIDTH
    pyxel.rect(NIGHTSTAND_X, NIGHTSTAND_TOP, NIGHTSTAND_WIDTH, 4, BROWN)
    pyxel.line(NIGHTSTAND_X, NIGHTSTAND_TOP, right - 1, NIGHTSTAND_TOP, GOLD)
    pyxel.rect(NIGHTSTAND_X + 3, NIGHTSTAND_TOP + 4, NIGHTSTAND_WIDTH - 6, 9, BROWN)
    pyxel.rectb(NIGHTSTAND_X + 3, NIGHTSTAND_TOP + 4, NIGHTSTAND_WIDTH - 6, 9, BLACK)
    pyxel.rect(NIGHTSTAND_X + NIGHTSTAND_WIDTH // 2 - 2, NIGHTSTAND_TOP + 7, 4, 2, GOLD)
    for leg in (NIGHTSTAND_X + 4, right - 6):
        pyxel.rect(leg, NIGHTSTAND_TOP + 13, 2, FLOOR_Y - NIGHTSTAND_TOP - 13, BROWN)


def asleep(clock: int) -> None:
    placement = spot("Pip idle")
    pyxel.blt(26, 130, placement.bank, placement.x, placement.y, 16, 16, CLEAR_KEY, rotate=270, scale=2)
    for z in range(3):
        rise = (clock + z * 12) % 36
        write(FONT, 44 + z * 5 + rise // 6, 128 - rise, "Z", STEEL, 1)


def stairwell() -> None:
    pyxel.cls(BLACK)
    draw_bricks(LAB_INK, 0, 0, pyxel.width, FLOOR_Y)
    draw_pipe(LAB_INK, 0, 10, pyxel.width, 6)
    width = RAIL_END[0] // STEPS
    for step in range(STEPS):
        top = RAIL_START[1] + 14 + step * (RAIL_END[1] - RAIL_START[1]) // STEPS
        pyxel.rect(step * width, top, width, FLOOR_Y - top, BROWN)
        pyxel.line(step * width, top, step * width + width - 1, top, EMBER)
        pyxel.line(step * width, top, step * width, FLOOR_Y, BLACK)
    for post in range(4, RAIL_END[0], 20):
        rail = RAIL_START[1] + (RAIL_END[1] - RAIL_START[1]) * post // RAIL_END[0]
        pyxel.line(post, rail, post, rail + 14, GOLD)
    for offset in range(3):
        pyxel.line(
            RAIL_START[0], RAIL_START[1] + offset, RAIL_END[0], RAIL_END[1] + offset, (WHITE, GOLD, EMBER)[offset]
        )
    pyxel.circ(RAIL_END[0] + 2, RAIL_END[1], 4, GOLD)
    rack()
    pyxel.rect(0, FLOOR_Y, pyxel.width, 32, DUSK)
    pyxel.line(0, FLOOR_Y, pyxel.width, FLOOR_Y, SLATE)
    for seam in range(0, pyxel.width, 32):
        pyxel.line(seam, FLOOR_Y + 1, seam, FLOOR_Y + 31, BLACK)


def rack() -> None:
    pyxel.rect(RACK_X, RACK_Y, 48, 52, BROWN)
    for column in range(3):
        for row in range(3):
            x, y = RACK_X + 3 + column * 15, RACK_Y + 3 + row * 16
            pyxel.rect(x, y, 12, 13, BLACK)
            if (column + row) % 2 == 0:
                pyxel.rect(x + 2, y + 6, 8, 5, WHITE)
    pyxel.rect(RACK_X + 4, 150, 40, 4, BROWN)
    pyxel.line(RACK_X + 4, 150, RACK_X + 43, 150, GOLD)
    for leg in (RACK_X + 6, RACK_X + 40):
        pyxel.rect(leg, 154, 2, FLOOR_Y - 154, BROWN)


def roof_row(scroll: int, gap: tuple[int, int]) -> None:
    for source, target in THEMES[0].tile_colors():
        pyxel.pal(source, target)
    first = scroll // 16 * 16
    for world in range(first, scroll + pyxel.width + 16, 16):
        if gap[0] <= world < gap[1]:
            continue
        for row, name in ((0, "Rooftop"), (1, "Wall")):
            placement = spot(name)
            pyxel.blt(world - scroll, STREET_Y + row * 16, placement.bank, placement.x, placement.y, 16, 16, CLEAR_KEY)
    pyxel.pal()


def clock_tower(x: int) -> None:
    pyxel.rect(x, 70, 24, 98, VIOLET)
    pyxel.tri(x - 4, 72, x + 28, 72, x + 12, 50, BLACK)
    pyxel.circ(x + 12, 90, 8, SKIN)
    pyxel.circb(x + 12, 90, 8, BLACK)
    pyxel.line(x + 12, 90, x + 10, 93, BLACK)
    pyxel.line(x + 12, 90, x + 10, 83, BLUE)
    pyxel.pset(x + 12, 90, RED)


def furnace(heat: float, clock: int) -> None:
    pyxel.circ(FURNACE_X + 62, FURNACE_TOP + 20, 60, BROWN)
    pyxel.circb(FURNACE_X + 62, FURNACE_TOP + 20, 60, BLACK)
    pyxel.circb(FURNACE_X + 62, FURNACE_TOP + 20, 52, RED if heat > HALF else DUSK)
    draw_bricks(FORGE_INK, FURNACE_X, FURNACE_TOP + 20, FURNACE_RIGHT, FLOOR_Y)
    for band in (FURNACE_TOP + 24, FURNACE_TOP + 70):
        draw_pipe(FORGE_INK, FURNACE_X, band, FURNACE_RIGHT - FURNACE_X, 5)
    draw_pipe(FORGE_INK, FURNACE_X + 54, 0, 16, FURNACE_TOP - 30)
    pyxel.elli(MOUTH_X, MOUTH_Y, MOUTH_WIDTH, MOUTH_HEIGHT, BLACK)
    pyxel.rect(MOUTH_X, MOUTH_Y + MOUTH_HEIGHT // 2, MOUTH_WIDTH, FLOOR_Y - MOUTH_Y - MOUTH_HEIGHT // 2, BLACK)
    for ring, (hot, cold) in enumerate(zip(HOT_RINGS, COLD_RINGS, strict=True)):
        inset = 6 + ring * 10 + ((clock // 4 + ring) % 3 if heat else 0)
        box = (MOUTH_X + inset, MOUTH_Y + inset, MOUTH_WIDTH - 2 * inset, MOUTH_HEIGHT * 2 - 2 * inset)
        pyxel.elli(*box, cold)
        pyxel.dither(heat)
        pyxel.elli(*box, hot)
        pyxel.dither(1.0)
    pyxel.rect(MOUTH_X - 4, FLOOR_Y - 4, MOUTH_WIDTH + 8, 4, SLATE)


def flames(heat: float, clock: int) -> None:
    middle = (len(FLAME_XS) - 1) / 2
    for index, x in enumerate(FLAME_XS):
        if abs(index - middle) >= heat * (middle + 1):
            continue
        lick = (clock // 3 + index * 5) % 6
        name = "Flame" if (clock // 5 + index) % 3 else "Ember"
        placement = spot(name)
        pyxel.blt(x, FLOOR_Y - 12 - lick, placement.bank, placement.x, placement.y, 8, 8, CLEAR_KEY, scale=2)


def silhouette(eyes_open: bool, x: int, y: int) -> None:
    for color in SILHOUETTE:
        pyxel.pal(color, color if eyes_open and color in EYES else BLACK)
    placement = spot("Ironmaw stomp 1")
    pyxel.blt(x, y, placement.bank, placement.x, placement.y, placement.width, placement.height, CLEAR_KEY)
    pyxel.pal()


def house(opened: bool, clock: int) -> None:
    pyxel.tri(HOUSE_LEFT - 8, HOUSE_TOP, pyxel.width + 8, HOUSE_TOP, 184, HOUSE_TOP - 34, BROWN)
    pyxel.trib(HOUSE_LEFT - 8, HOUSE_TOP, pyxel.width + 8, HOUSE_TOP, 184, HOUSE_TOP - 34, BLACK)
    draw_bricks(HOUSE_INK, HOUSE_LEFT, HOUSE_TOP, pyxel.width, STREET_Y)
    pyxel.circ(142, 96, 11, BROWN)
    pyxel.circ(142, 96, 8, GOLD if clock // 20 % 4 else EMBER)
    pyxel.line(134, 96, 150, 96, BROWN)
    door_height = STREET_Y - HOUSE_DOOR_Y
    pyxel.rect(HOUSE_DOOR_X - 3, HOUSE_DOOR_Y - 3, HOUSE_DOOR_WIDTH + 6, door_height + 3, BROWN)
    if opened:
        pyxel.rect(HOUSE_DOOR_X, HOUSE_DOOR_Y, HOUSE_DOOR_WIDTH, door_height, EMBER)
        pyxel.dither(0.5)
        pyxel.rect(HOUSE_DOOR_X + 4, HOUSE_DOOR_Y + 4, HOUSE_DOOR_WIDTH - 8, door_height - 4, GOLD)
        pyxel.dither(1.0)
        pyxel.rect(HOUSE_DOOR_X, HOUSE_DOOR_Y, 6, door_height, GREEN)
    else:
        pyxel.rect(HOUSE_DOOR_X, HOUSE_DOOR_Y, HOUSE_DOOR_WIDTH, door_height, GREEN)
        pyxel.rectb(HOUSE_DOOR_X + 4, HOUSE_DOOR_Y + 4, HOUSE_DOOR_WIDTH - 8, 18, BLACK)
        pyxel.circb(HOUSE_DOOR_X + HOUSE_DOOR_WIDTH // 2, HOUSE_DOOR_Y + 30, 3, GOLD)
    pyxel.rect(HOUSE_DOOR_X - 6, STREET_Y, HOUSE_DOOR_WIDTH + 12, 3, SLATE)


def street() -> None:
    pyxel.rect(0, STREET_Y, pyxel.width, pyxel.height - STREET_Y, SLATE)
    pyxel.line(0, STREET_Y, pyxel.width, STREET_Y, STEEL)
    for x in range(0, pyxel.width, 24):
        pyxel.line(x, STREET_Y + 1, x + 8, STREET_Y + 12, DUSK)


def forge_room(heat: float, clock: int) -> None:
    pyxel.cls(BLACK)
    draw_bricks(SOOT_INK, 0, 0, pyxel.width, FLOOR_Y)
    furnace(heat, clock)
    pyxel.rect(0, FLOOR_Y, pyxel.width, pyxel.height - FLOOR_Y, BLACK)
    pyxel.line(0, FLOOR_Y, pyxel.width, FLOOR_Y, SLATE)


def canal(clock: int) -> None:
    pyxel.rect(WORKS_BANK, STREET_Y + 4, pyxel.width - WORKS_BANK, pyxel.height - STREET_Y - 4, NIGHT)
    for row, y in enumerate(range(STREET_Y + 10, pyxel.height, 8)):
        drift = (clock // 3 + row * 11) % 24
        for x in range(WORKS_BANK - 24 + drift, pyxel.width, 24):
            pyxel.line(x, y, x + 6, y, BLUE)
    pyxel.rect(WORKS_BANK, BRIDGE_Y, pyxel.width - WORKS_BANK, 4, BROWN)
    pyxel.line(WORKS_BANK, BRIDGE_Y, pyxel.width, BRIDGE_Y, GOLD)
    for post in range(WORKS_BANK + 6, pyxel.width, 16):
        pyxel.rect(post, BRIDGE_Y + 4, 3, pyxel.height - BRIDGE_Y - 4, BROWN)


def gate(left: int, clock: int, eyes: bool) -> None:
    middle, half = left + GATE_WIDTH // 2, GATE_WIDTH // 2
    pyxel.circ(middle, GATE_TOP, half, GOLD)
    pyxel.rect(left, GATE_TOP, GATE_WIDTH, BRIDGE_Y - GATE_TOP, GOLD)
    pyxel.circ(middle, GATE_TOP, half - 2, BLACK)
    pyxel.rect(left + 2, GATE_TOP, GATE_WIDTH - 4, BRIDGE_Y - GATE_TOP, BLACK)
    pyxel.dither(0.25 + clock // 8 % 3 * 0.125)
    pyxel.rect(left + 2, BRIDGE_Y - 8, GATE_WIDTH - 4, 8, RED)
    pyxel.dither(1.0)
    if eyes and clock % 50 > 4:
        pyxel.rect(middle - 4, GATE_TOP + 2, 2, 2, RED)
        pyxel.rect(middle + 2, GATE_TOP + 2, 2, 2, RED)


def forge_works(clock: int) -> None:
    for stack in WORKS_STACKS:
        pyxel.rect(stack, STACK_TOP, 10, WORKS_TOP - STACK_TOP, BROWN)
        pyxel.rect(stack - 1, STACK_TOP, 12, 3, BLACK)
        draw_steam(stack + 5, STACK_TOP - 2, clock + stack, FORGE_INK)
    tooth = (WORKS_RIGHT - WORKS_LEFT) // 3
    for left in range(WORKS_LEFT, WORKS_RIGHT, tooth):
        pyxel.tri(left, WORKS_TOP, left + tooth, WORKS_TOP, left + tooth, WORKS_TOP - 18, BLACK)
    draw_bricks(SOOT_INK, WORKS_LEFT, WORKS_TOP, WORKS_RIGHT, pyxel.height)
    for index, x in enumerate(range(WORKS_LEFT + 8, WORKS_RIGHT - 8, 16)):
        pyxel.rect(x, WORKS_TOP + 10, 8, 10, EMBER if (clock // 6 + index) % 3 else RED)
    plate = text_width(WORKS_SIGN, 1) + 6
    left = (WORKS_LEFT + WORKS_RIGHT - plate) // 2
    pyxel.rect(left, WORKS_TOP + 28, plate, 11, BLACK)
    write(FONT, left + 3, WORKS_TOP + 30, WORKS_SIGN, GOLD, 1)
    gate(WORKS_LEFT, clock, True)
    gate(WORKS_RIGHT - GATE_WIDTH, clock, False)


def cottage(clock: int) -> None:
    pyxel.rect(COTTAGE_LEFT - 8, STREET_Y, pyxel.width - COTTAGE_LEFT + 8, pyxel.height - STREET_Y, SLATE)
    pyxel.line(COTTAGE_LEFT - 8, STREET_Y, pyxel.width, STREET_Y, STEEL)
    right = COTTAGE_LEFT + COTTAGE_WIDTH
    pyxel.rect(right - 12, COTTAGE_TOP - 22, 6, 12, BROWN)
    draw_steam(right - 9, COTTAGE_TOP - 24, clock, LAB_INK)
    roof = (COTTAGE_LEFT - 4, COTTAGE_TOP, right + 4, COTTAGE_TOP, COTTAGE_LEFT + COTTAGE_WIDTH // 2, COTTAGE_TOP - 20)
    pyxel.tri(*roof, BROWN)
    pyxel.trib(*roof, BLACK)
    draw_bricks(HOUSE_INK, COTTAGE_LEFT, COTTAGE_TOP, right, STREET_Y)
    pyxel.rect(COTTAGE_LEFT + 5, COTTAGE_TOP + 8, 10, 10, GOLD if clock // 20 % 4 else EMBER)
    pyxel.line(COTTAGE_LEFT + 10, COTTAGE_TOP + 8, COTTAGE_LEFT + 10, COTTAGE_TOP + 17, BROWN)
    pyxel.line(COTTAGE_LEFT + 5, COTTAGE_TOP + 13, COTTAGE_LEFT + 14, COTTAGE_TOP + 13, BROWN)
    pyxel.rect(right - 14, STREET_Y - 18, 10, 18, GREEN)
    pyxel.pset(right - 6, STREET_Y - 9, GOLD)
