import pyxel

from retrospeedlab.games.drumfort.grid import (
    COLUMNS,
    GRID_BOTTOM,
    GRID_LEFT,
    GRID_RIGHT,
    GRID_TOP,
    LANE_HEIGHT,
    LANES,
    TILE_WIDTH,
    column_left,
    lane_top,
)
from retrospeedlab.games.drumfort.palette import BRASS, BRONZE, CREAM, GOLD, IRON, NIGHT, SKY, STEEL
from retrospeedlab.games.drumfort.sprites import blit
from retrospeedlab.games.drumfort.themes import (
    CHIMNEYS,
    EMBERS,
    HILLS,
    LEAVES,
    ORCHARD,
    PIPES,
    RAIN,
    ROOFS,
    SMOKE,
    STARS,
    TOWERS,
    Theme,
)

HORIZON_TOP, HORIZON_BOTTOM = 32, GRID_TOP
SCREEN_WIDTH = 256
HASH = 2654435761
HASH_MASK = 0xFFFF
SPECKS_PER_TILE = 3
WEATHER_DROPS = 26
FIELD_HEIGHT = 240 - HORIZON_TOP
GEAR_X = 13
CURVE_BAND = 8
CURVE_SHADES = (0.6, 0.4, 0.2)
DRUM_END_HALF = 5


def scatter(index: int, salt: int) -> int:
    return ((index + 1) * HASH + salt * 40503) >> 7 & HASH_MASK


def draw_sky(theme: Theme) -> None:
    top, low = theme.sky
    pyxel.rect(0, HORIZON_TOP, SCREEN_WIDTH, HORIZON_BOTTOM - HORIZON_TOP, top)
    pyxel.dither(0.5)
    pyxel.rect(0, HORIZON_BOTTOM - 5, SCREEN_WIDTH, 5, low)
    pyxel.dither(1.0)
    pyxel.circ(206, HORIZON_TOP + 4, 4, theme.sun)


def draw_hills(theme: Theme) -> None:
    for x in range(0, SCREEN_WIDTH, 2):
        height = 3 + (scatter(x // 16, 1) % 5 + (x % 32 if x % 64 < 32 else 32 - x % 32) // 8)
        pyxel.line(x, HORIZON_BOTTOM - height, x, HORIZON_BOTTOM, theme.ridge[0])
        pyxel.line(x + 1, HORIZON_BOTTOM - height + 1, x + 1, HORIZON_BOTTOM, theme.ridge[0])


def draw_orchard(theme: Theme) -> None:
    for index in range(13):
        x = index * 20 + scatter(index, 2) % 8
        pyxel.rect(x, HORIZON_BOTTOM - 4, 2, 4, theme.ridge[1])
        pyxel.circ(x + 1, HORIZON_BOTTOM - 7, 4, theme.ridge[0])
        pyxel.pset(x - 1, HORIZON_BOTTOM - 8, theme.speck)
        pyxel.pset(x + 3, HORIZON_BOTTOM - 6, theme.speck)


def draw_chimneys(theme: Theme) -> None:
    pyxel.rect(0, HORIZON_BOTTOM - 4, SCREEN_WIDTH, 4, theme.ridge[0])
    for index in range(9):
        x = index * 30 + scatter(index, 3) % 10
        height = 6 + scatter(index, 4) % 6
        pyxel.rect(x, HORIZON_BOTTOM - height, 5, height, theme.ridge[0])
        pyxel.pset(x + 2, HORIZON_BOTTOM - height - 1, theme.sun)


def draw_towers(theme: Theme) -> None:
    for index in range(10):
        x = index * 27 + scatter(index, 5) % 9
        height = 5 + scatter(index, 6) % 8
        pyxel.rect(x, HORIZON_BOTTOM - height, 7, height, theme.ridge[0])
        pyxel.circb(x + 3, HORIZON_BOTTOM - height - 2, 2, theme.ridge[0])
        pyxel.pset(x + 3, HORIZON_BOTTOM - height + 2, theme.speck)


def draw_roofs(theme: Theme) -> None:
    for index in range(12):
        x = index * 22
        height = 4 + scatter(index, 7) % 5
        pyxel.tri(x, HORIZON_BOTTOM, x + 11, HORIZON_BOTTOM - height - 4, x + 22, HORIZON_BOTTOM, theme.ridge[0])
        pyxel.rect(x + 4, HORIZON_BOTTOM - height, 14, height, theme.ridge[0])


def draw_pipes(theme: Theme) -> None:
    pyxel.rect(0, HORIZON_BOTTOM - 7, SCREEN_WIDTH, 3, theme.ridge[1])
    for index in range(8):
        x = index * 34 + scatter(index, 8) % 12
        pyxel.rect(x, HORIZON_TOP + 2, 4, HORIZON_BOTTOM - HORIZON_TOP - 2, theme.ridge[0])
        pyxel.rect(x - 1, HORIZON_BOTTOM - 8, 6, 2, theme.ridge[1])


SKYLINES = {
    HILLS: draw_hills,
    ORCHARD: draw_orchard,
    CHIMNEYS: draw_chimneys,
    TOWERS: draw_towers,
    ROOFS: draw_roofs,
    PIPES: draw_pipes,
}


def draw_stave(theme: Theme, row: int, top: int) -> None:
    pyxel.rect(GRID_LEFT, top, GRID_RIGHT - GRID_LEFT, LANE_HEIGHT, theme.ground[row % 2])
    pyxel.line(GRID_LEFT, top, GRID_RIGHT - 1, top, NIGHT)
    for column in range(COLUMNS):
        x = column_left(column)
        for speck in range(SPECKS_PER_TILE):
            salt = row * COLUMNS + column
            px = x + 2 + scatter(salt, speck * 2) % (TILE_WIDTH - 4)
            py = top + 2 + scatter(salt, speck * 2 + 1) % (LANE_HEIGHT - 8)
            pyxel.pset(px, py, theme.speck)


def draw_curve() -> None:
    for band, shade in enumerate(CURVE_SHADES):
        pyxel.dither(shade)
        pyxel.rect(GRID_LEFT, GRID_TOP + band * CURVE_BAND, GRID_RIGHT - GRID_LEFT, CURVE_BAND, NIGHT)
        pyxel.rect(GRID_LEFT, GRID_BOTTOM - (band + 1) * CURVE_BAND, GRID_RIGHT - GRID_LEFT, CURVE_BAND, NIGHT)
    pyxel.dither(1.0)


def draw_drum_end(theme: Theme) -> None:
    height = GRID_BOTTOM - GRID_TOP + 4
    pyxel.elli(GRID_RIGHT - 1, GRID_TOP - 2, DRUM_END_HALF * 2, height, BRONZE)
    pyxel.ellib(GRID_RIGHT - 1, GRID_TOP - 2, DRUM_END_HALF * 2, height, BRASS)
    pyxel.line(
        GRID_RIGHT + DRUM_END_HALF - 1, GRID_TOP + 6, GRID_RIGHT + DRUM_END_HALF - 1, GRID_BOTTOM - 6, theme.speck
    )


def draw_runway(theme: Theme) -> None:
    pyxel.rect(GRID_RIGHT, GRID_TOP, SCREEN_WIDTH - GRID_RIGHT, LANES * LANE_HEIGHT, theme.ridge[1])
    pyxel.dither(0.5)
    pyxel.rect(GRID_RIGHT, GRID_TOP, 4, LANES * LANE_HEIGHT, theme.ground[0])
    pyxel.dither(1.0)


def draw_field(theme: Theme) -> None:
    draw_sky(theme)
    SKYLINES[theme.skyline](theme)
    draw_runway(theme)


def draw_gate(danger: tuple[bool, ...], frame: int, gear: int) -> None:
    pyxel.rect(0, GRID_TOP, GRID_LEFT, LANES * LANE_HEIGHT, IRON)
    pyxel.rect(GRID_LEFT - 4, GRID_TOP, 4, LANES * LANE_HEIGHT, BRONZE)
    pyxel.line(GRID_LEFT - 4, GRID_TOP, GRID_LEFT - 4, GRID_TOP + LANES * LANE_HEIGHT, BRASS)
    for lane in range(LANES):
        y = lane_top(lane)
        pyxel.line(0, y, GRID_LEFT - 5, y, NIGHT)
        if danger[lane] and frame % 16 < 8:
            pyxel.rect(GRID_LEFT - 4, y + 2, 4, LANE_HEIGHT - 4, GOLD)
    for brick in range(0, LANES * LANE_HEIGHT, 6):
        pyxel.line(0, GRID_TOP + brick, 2, GRID_TOP + brick, STEEL)
    for lane in range(LANES):
        blit(f"Gear {gear}", GEAR_X, lane_top(lane) + LANE_HEIGHT // 2)


def draw_weather(theme: Theme, frame: int) -> None:
    if theme.weather == RAIN:
        for drop in range(WEATHER_DROPS):
            x = (scatter(drop, 9) + frame * 2) % SCREEN_WIDTH
            y = HORIZON_TOP + (scatter(drop, 10) + frame * 6) % FIELD_HEIGHT
            pyxel.line(x, y, x - 2, y + 5, SKY)
    elif theme.weather == STARS:
        for star in range(12):
            if (frame // 8 + star) % 5:
                pyxel.pset(scatter(star, 11) % SCREEN_WIDTH, HORIZON_TOP + scatter(star, 12) % 8, CREAM)
    elif theme.weather in (LEAVES, EMBERS, SMOKE):
        drift(theme, frame)


def drift(theme: Theme, frame: int) -> None:
    for flake in range(10):
        x = (scatter(flake, 13) - frame // 2) % SCREEN_WIDTH
        y = HORIZON_TOP + (scatter(flake, 14) + frame // 3 + flake * 17) % FIELD_HEIGHT
        pyxel.pset(x, y, theme.speck)
        pyxel.pset(x + 1, y, theme.speck)
