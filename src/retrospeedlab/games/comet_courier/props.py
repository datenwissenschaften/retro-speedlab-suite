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
from retrospeedlab.games.shared.font import write
from retrospeedlab.games.shared.lab import FLOOR_Y, LabInk, draw_bricks, draw_pipe

LAB_INK = LabInk(FONT, BLACK, BROWN, NIGHT, GOLD, EMBER, WHITE, STEEL, NIGHT, GOLD, DUSK)
FORGE_INK = LabInk(FONT, BLACK, BROWN, BLACK, GOLD, RED, WHITE, SLATE, NIGHT, GOLD, DUSK)
SOOT_INK = LabInk(FONT, BLACK, DUSK, BLACK, GOLD, RED, WHITE, SLATE, NIGHT, GOLD, DUSK)
HOUSE_INK = LabInk(FONT, BLACK, ROSE, DUSK, GOLD, VIOLET, WHITE, STEEL, NIGHT, GOLD, BROWN)
STREET_Y = 168
STOOL_X, STOOL_TOP = 104, 150
RAIL_START, RAIL_END = (0, 48), (204, 148)
STEPS = 10
RACK_X, RACK_Y = 200, 64
FURNACE_X, FURNACE_TOP, FURNACE_RIGHT = 128, 64, 252
MOUTH_X, MOUTH_Y, MOUTH_WIDTH, MOUTH_HEIGHT = 150, 104, 84, 64
HOUSE_LEFT, HOUSE_TOP = 112, 64
HOUSE_DOOR_X, HOUSE_DOOR_Y, HOUSE_DOOR_WIDTH = 172, 112, 32
TABLE_X, TABLE_Y = 176, 150
SILHOUETTE = tuple(range(16))
EYES = (RED, GOLD, WHITE)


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


def stool() -> None:
    pyxel.rect(STOOL_X, STOOL_TOP, 20, 4, BROWN)
    pyxel.line(STOOL_X, STOOL_TOP, STOOL_X + 19, STOOL_TOP, GOLD)
    for leg in (STOOL_X + 2, STOOL_X + 16):
        pyxel.rect(leg, STOOL_TOP + 4, 2, FLOOR_Y - STOOL_TOP - 4, BROWN)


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
    pyxel.line(x + 12, 90, x + 12, 84, BLACK)
    pyxel.line(x + 12, 90, x + 9, 94, BLACK)


def furnace(hot: bool, clock: int) -> None:
    pyxel.circ(FURNACE_X + 62, FURNACE_TOP + 20, 60, BROWN)
    pyxel.circb(FURNACE_X + 62, FURNACE_TOP + 20, 60, BLACK)
    pyxel.circb(FURNACE_X + 62, FURNACE_TOP + 20, 52, RED if hot else DUSK)
    draw_bricks(FORGE_INK, FURNACE_X, FURNACE_TOP + 20, FURNACE_RIGHT, FLOOR_Y)
    for band in (FURNACE_TOP + 24, FURNACE_TOP + 70):
        draw_pipe(FORGE_INK, FURNACE_X, band, FURNACE_RIGHT - FURNACE_X, 5)
    draw_pipe(FORGE_INK, FURNACE_X + 54, 0, 16, FURNACE_TOP - 30)
    pyxel.elli(MOUTH_X, MOUTH_Y, MOUTH_WIDTH, MOUTH_HEIGHT, BLACK)
    pyxel.rect(MOUTH_X, MOUTH_Y + MOUTH_HEIGHT // 2, MOUTH_WIDTH, FLOOR_Y - MOUTH_Y - MOUTH_HEIGHT // 2, BLACK)
    inner = (RED, EMBER, GOLD) if hot else (DUSK, SLATE, DUSK)
    for ring, color in enumerate(inner):
        flicker = (clock // 4 + ring) % 3 if hot else 0
        inset = 6 + ring * 10 + flicker
        pyxel.elli(MOUTH_X + inset, MOUTH_Y + inset, MOUTH_WIDTH - 2 * inset, MOUTH_HEIGHT * 2 - 2 * inset, color)
    pyxel.rect(MOUTH_X - 4, FLOOR_Y - 4, MOUTH_WIDTH + 8, 4, SLATE)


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
        pyxel.rect(TABLE_X, TABLE_Y, 24, 3, BROWN)
        pyxel.rect(TABLE_X + 10, TABLE_Y + 3, 4, STREET_Y - TABLE_Y - 3, BROWN)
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
