import pyxel

from retrospeedlab.games.duskstep.codes import MIDNIGHT
from retrospeedlab.games.duskstep.draw import tile
from retrospeedlab.games.duskstep.layout import FRAME
from retrospeedlab.games.duskstep.palette import COBBLE, CREAM, DUSK, INK, MOON, NIGHT, ROSE, SKY, STONE, SUN, WOOD
from retrospeedlab.games.duskstep.stage import column
from retrospeedlab.games.duskstep.street import FLOOR_ROW, Column
from retrospeedlab.games.duskstep.tuning import BAND_HEIGHT, BAND_ROWS, BAND_TOPS, SCREEN_WIDTH, TILE
from retrospeedlab.games.shared.ram import Memory

SKYLINE = ((0, 30, 34), (34, 22, 52), (60, 38, 26), (102, 26, 44), (132, 34, 30), (170, 18, 56), (192, 40, 38))
SKYLINE_REPEAT = 240
SKYLINE_DRIFT = 3
STARS = 26
STAR_STEP, STAR_RISE = 53, 29
STAR_SKY = 46
STAR_DRIFT = 8
CLOUDS = ((20, 14, 22), (110, 26, 30), (190, 10, 18))
CLOUD_DRIFT = 6
CLOUD_REPEAT = 300
ORB_X, ORB_Y = 214, 15
WINDOW_GAP = 8
TALL_RUN = 3


def stars(top: int, drift: int, frame: int) -> None:
    for index in range(STARS):
        x = (index * STAR_STEP - drift // STAR_DRIFT) % SCREEN_WIDTH
        y = top + 2 + index * STAR_RISE % STAR_SKY
        twinkle = (frame // 16 + index) % 5 == 0
        pyxel.pset(x, y, CREAM if twinkle else MOON if index % 3 else DUSK)


def clouds(top: int, drift: int) -> None:
    for x, y, width in CLOUDS:
        left = (x - drift // CLOUD_DRIFT) % CLOUD_REPEAT - width
        pyxel.elli(left, top + y, width, 7, CREAM)
        pyxel.elli(left + width // 3, top + y - 4, width // 2, 7, CREAM)


def skyline(top: int, drift: int, midnight: bool) -> None:
    base = top + BAND_HEIGHT - TILE
    shift = drift // SKYLINE_DRIFT % SKYLINE_REPEAT
    for repeat in range(SCREEN_WIDTH // SKYLINE_REPEAT + 2):
        for x, width, height in SKYLINE:
            left = repeat * SKYLINE_REPEAT + x - shift
            pyxel.rect(left, base - height, width, height, DUSK if midnight else COBBLE)
            for row in range(base - height + 5, base - 4, WINDOW_GAP):
                for spot in range(left + 4, left + width - 4, WINDOW_GAP):
                    lit = midnight and (spot // WINDOW_GAP + row) % 3 == 0
                    pyxel.rect(spot, row, 3, 3, SUN if lit else NIGHT if midnight else STONE)


def backdrop(band: int, drift: int, frame: int) -> None:
    top, midnight = BAND_TOPS[band], band == MIDNIGHT
    pyxel.rect(0, top, SCREEN_WIDTH, BAND_HEIGHT, NIGHT if midnight else SKY)
    if midnight:
        stars(top, drift, frame)
        pyxel.circ(ORB_X, top + ORB_Y, 8, MOON)
        pyxel.circ(ORB_X + 4, top + ORB_Y - 3, 7, NIGHT)
    else:
        pyxel.circ(ORB_X, top + ORB_Y, 9, SUN)
        clouds(top, drift)
    skyline(top, drift, midnight)


def solid_tile(each: Column, number: int, row: int) -> str:
    bit = 1 << row
    if row < FLOOR_ROW and not each.solid & bit << 1:
        return "Awning"
    if row == 0 or not each.solid & bit >> 1:
        return "Rail" if each.rail else "Rooftop"
    tall = bin(each.solid).count("1") >= TALL_RUN
    return "Window" if tall and (number + row) % 2 == 0 else "Bricks"


def pit(x: int, top: int) -> None:
    floor = top + FLOOR_ROW * TILE
    pyxel.dither(0.5)
    pyxel.rect(x, floor, TILE, TILE // 2, INK)
    pyxel.dither(1.0)
    pyxel.rect(x, floor + TILE // 2, TILE, TILE // 2, INK)


def draw_column(each: Column, number: int, x: int, top: int, midnight: bool) -> None:
    if not (each.solid | each.ledge) & 1 << FLOOR_ROW:
        pit(x, top)
    for row in range(BAND_ROWS):
        y, bit = top + row * TILE, 1 << row
        if each.solid & bit:
            tile(solid_tile(each, number, row), x, y, midnight)
        if each.ledge & bit:
            tile("Plank", x, y, midnight)
        if each.spike & bit:
            tile("Spikes", x, y, midnight)


def lamp(x: int, top: int, lit: bool) -> None:
    floor = top + FLOOR_ROW * TILE
    pyxel.rect(x + 3, floor - 40, 2, 40, INK)
    pyxel.rect(x, floor - 46, 8, 7, SUN if lit else STONE)
    pyxel.rectb(x, floor - 46, 8, 7, INK)
    pyxel.tri(x + 5, floor - 38, x + 14, floor - 34, x + 5, floor - 30, ROSE if lit else WOOD)


def postbox(x: int, top: int) -> None:
    floor = top + FLOOR_ROW * TILE
    pyxel.rect(x, floor - 18, 12, 18, ROSE)
    pyxel.rectb(x, floor - 18, 12, 18, INK)
    pyxel.rect(x + 2, floor - 14, 8, 2, INK)


def draw_band(ram: Memory, band: int, view: int, marks: tuple[tuple[int, bool], ...], end: int | None) -> None:
    top, midnight = BAND_TOPS[band], band == MIDNIGHT
    pyxel.clip(0, top, SCREEN_WIDTH, BAND_HEIGHT)
    backdrop(band, view, ram[FRAME])
    first = view // TILE
    for number in range(first, first + SCREEN_WIDTH // TILE + 2):
        draw_column(column(ram, band, number), number, number * TILE - view, top, midnight)
    for x, lit in marks:
        lamp(x - view, top, lit)
    if end is not None:
        postbox(end - view, top)
    pyxel.clip()
