import pyxel

from retrospeedlab.games.saltskid.course import Course
from retrospeedlab.games.saltskid.draw import sprite_turned
from retrospeedlab.games.saltskid.fxview import PLACES
from retrospeedlab.games.saltskid.geometry import track_of
from retrospeedlab.games.saltskid.layout import (
    CHARGE,
    ENDLESS,
    ENDLESS_CLEARED,
    FRAME,
    LAP,
    LAST_LAP,
    PLACE,
    SKIFF_X,
    SKIFF_Y,
    TIMER,
    WIND_ANGLE,
    WIND_POWER,
)
from retrospeedlab.games.saltskid.looks import LOOKS, PLAYER, SAIL_COLORS
from retrospeedlab.games.saltskid.palette import DUSK, GOLD, HAZE, INK, NIGHT, ORANGE, SALT, SKY, SLATE
from retrospeedlab.games.saltskid.rivals import rival_views
from retrospeedlab.games.saltskid.sheet import FONT
from retrospeedlab.games.saltskid.skiff import sail_level
from retrospeedlab.games.saltskid.tuning import CHARGE_LEVELS, HUD_HEIGHT, SCREEN_HEIGHT, SCREEN_WIDTH, SUBPIXELS
from retrospeedlab.games.shared.clock import stopwatch
from retrospeedlab.games.shared.font import GLYPH_HEIGHT, text_width, write, write_shadowed
from retrospeedlab.games.shared.ram import Memory, triple, word

PLACE_COLORS = (GOLD, HAZE, ORANGE, SLATE)
MAP_WIDTH, MAP_HEIGHT = 64, 48
MAP_LEFT = SCREEN_WIDTH - 6 - MAP_WIDTH
MAP_TOP = SCREEN_HEIGHT - 6 - MAP_HEIGHT
METER_LEFT, METER_TOP = 6, SCREEN_HEIGHT - 17
METER_WIDTH = 46
METER_HEIGHT = 17
PIPS_LEFT = 27
PIP_GAP = 7
PIP_WIDTH = 5
BAR_DROP = 9
DOT = 3
GUST_HEIGHT = 13


def draw_bar(ram: Memory, course: Course) -> None:
    pyxel.rect(0, 0, SCREEN_WIDTH, HUD_HEIGHT, NIGHT)
    pyxel.line(0, HUD_HEIGHT - 1, SCREEN_WIDTH, HUD_HEIGHT - 1, DUSK)
    lap = min(course.laps, ram[LAP] + 1)
    write(FONT, 4, 2, f"LAP {lap}/{course.laps}", SALT, 1)
    if ram[ENDLESS]:
        write(FONT, 4, 10, f"ENDLESS {word(ram, ENDLESS_CLEARED)}", SKY, 1)
    else:
        write(FONT, 4, 10, course.name, HAZE, 1)
    place = min(len(PLACES) - 1, ram[PLACE])
    text = PLACES[place]
    write_shadowed(FONT, (SCREEN_WIDTH - text_width(text, 2)) // 2, 2, text, (PLACE_COLORS[place], INK), 2)
    clock = stopwatch(triple(ram, TIMER))
    write(FONT, SCREEN_WIDTH - 4 - text_width(clock, 1), 2, clock, SALT, 1)
    last = triple(ram, LAST_LAP)
    if last:
        text = f"LAP {stopwatch(last)}"
        write(FONT, SCREEN_WIDTH - 4 - text_width(text, 1), 10, text, HAZE, 1)


def box(left: int, top: int, width: int, height: int) -> None:
    pyxel.rect(left, top, width, height, NIGHT)
    pyxel.rectb(left, top, width, height, DUSK)


def draw_meter(ram: Memory) -> None:
    charge = word(ram, CHARGE)
    level = sail_level(charge)
    box(METER_LEFT - 3, METER_TOP - 3, METER_WIDTH + 6, METER_HEIGHT)
    write(FONT, METER_LEFT, METER_TOP, "SAIL", SAIL_COLORS[level] if level else HAZE, 1)
    for pip in range(len(CHARGE_LEVELS)):
        color = SAIL_COLORS[pip + 1] if pip < level else DUSK
        pyxel.rect(METER_LEFT + PIPS_LEFT + pip * PIP_GAP, METER_TOP, PIP_WIDTH, GLYPH_HEIGHT, color)
    fill = min(METER_WIDTH, charge * METER_WIDTH // CHARGE_LEVELS[-1])
    pyxel.rect(METER_LEFT, METER_TOP + BAR_DROP, METER_WIDTH, 2, DUSK)
    pyxel.rect(METER_LEFT, METER_TOP + BAR_DROP, fill, 2, SAIL_COLORS[max(1, level)])


def map_point(course: Course, x: int, y: int) -> tuple[int, int]:
    scale = min(MAP_WIDTH / course.width, MAP_HEIGHT / course.height)
    return MAP_LEFT + round(x * scale), MAP_TOP + round(y * scale)


def draw_map(ram: Memory, course: Course) -> None:
    box(MAP_LEFT - 3, MAP_TOP - 3, MAP_WIDTH + 6, MAP_HEIGHT + 6)
    for x, y in track_of(course).nodes[::2]:
        pyxel.pset(*map_point(course, x, y), SLATE)
    for view in rival_views(ram):
        mx, my = map_point(course, view.x, view.y)
        pyxel.rect(mx - 1, my - 1, DOT, DOT, LOOKS[course.rivals[view.slot].look].hull)
    mx, my = map_point(course, triple(ram, SKIFF_X) // SUBPIXELS, triple(ram, SKIFF_Y) // SUBPIXELS)
    blink = ram[FRAME] // 8 % 2
    pyxel.rect(mx - 1, my - 1, DOT, DOT, SALT if blink else LOOKS[PLAYER].hull)


def draw_gust(ram: Memory) -> None:
    power = ram[WIND_POWER]
    if not power:
        return
    top = MAP_TOP - GUST_HEIGHT - 3
    box(MAP_LEFT - 3, top, MAP_WIDTH + 6, GUST_HEIGHT)
    write(FONT, MAP_LEFT, top + 3, "WIND", HAZE, 1)
    sprite_turned("Gust", MAP_LEFT + 28, top + 2, ram[WIND_ANGLE] * 360 / 256)
    for bar in range(power):
        pyxel.rect(MAP_LEFT + 42 + bar * 5, top + 8 - bar * 2, 3, 2 + bar * 2, GOLD)


def draw_hud(ram: Memory, course: Course) -> None:
    draw_bar(ram, course)
    draw_meter(ram)
    draw_map(ram, course)
    draw_gust(ram)
