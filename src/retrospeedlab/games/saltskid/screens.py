import pyxel

from retrospeedlab.games.saltskid.course import Course
from retrospeedlab.games.saltskid.courses import COURSES
from retrospeedlab.games.saltskid.draw import scaled_sprite, sprite
from retrospeedlab.games.saltskid.geometry import track_of
from retrospeedlab.games.saltskid.layout import (
    ENDLESS,
    ENDLESS_CLEARED,
    FRAME,
    LEVEL,
    MODE_TIMER,
    OVERTAKES,
    RETRIES,
    SAILS_FIRED,
    SPLIT_SIZE,
    SPLITS,
    TIMER,
)
from retrospeedlab.games.saltskid.looks import LOOKS, PLAYER
from retrospeedlab.games.saltskid.palette import DUSK, GOLD, HAZE, INK, NIGHT, SALT, SKY, SLATE
from retrospeedlab.games.saltskid.sheet import FONT
from retrospeedlab.games.saltskid.themes import THEMES
from retrospeedlab.games.saltskid.title import draw_flat, draw_sky
from retrospeedlab.games.saltskid.tuning import SCREEN_WIDTH
from retrospeedlab.games.shared.clock import stopwatch
from retrospeedlab.games.shared.font import text_width, write, write_centered
from retrospeedlab.games.shared.ram import Memory, triple, word

MAP_BOX = (68, 70, 120, 84)
PORTRAIT_Y = 166
PORTRAIT_GAP = 44
SPLIT_TOP = 66
SPLIT_GAP = 11


def draw_band(course: Course, y: int) -> None:
    theme = THEMES[course.theme]
    pyxel.rect(0, y, SCREEN_WIDTH, 8, theme.sand)
    for x in range(0, SCREEN_WIDTH, 6):
        pyxel.pset(x + y % 3, y + 2 + x % 4, theme.ripple)
    pyxel.line(0, y, SCREEN_WIDTH, y, theme.kerb)
    pyxel.line(0, y + 7, SCREEN_WIDTH, y + 7, theme.kerb)


def draw_course_map(course: Course) -> None:
    left, top, width, height = MAP_BOX
    scale = min(width / course.width, height / course.height)
    offset_x = left + (width - course.width * scale) / 2
    offset_y = top + (height - course.height * scale) / 2
    nodes = track_of(course).nodes
    for (x0, y0), (x1, y1) in zip(nodes, (*nodes[1:], nodes[0])):
        pyxel.line(offset_x + x0 * scale, offset_y + y0 * scale, offset_x + x1 * scale, offset_y + y1 * scale, SALT)
    sprite("Flag", round(offset_x + nodes[0][0] * scale) - 1, round(offset_y + nodes[0][1] * scale) - 8)


def draw_lineup(course: Course) -> None:
    looks = [LOOKS[PLAYER], *(LOOKS[rival.look] for rival in course.rivals)]
    left = (SCREEN_WIDTH - (len(looks) - 1) * PORTRAIT_GAP) // 2
    for index, look in enumerate(looks):
        x = left + index * PORTRAIT_GAP
        pyxel.rect(x - 10, PORTRAIT_Y - 2, 20, 20, look.hull)
        sprite(look.portrait, x - 8, PORTRAIT_Y)
        write(FONT, x - text_width(look.name, 1) // 2, PORTRAIT_Y + 22, look.name, look.trim, 1)


def draw_intro(ram: Memory, course: Course) -> None:
    pyxel.cls(NIGHT)
    draw_band(course, 4)
    draw_band(course, 228)
    if ram[ENDLESS]:
        heading = f"ENDLESS RACE {word(ram, ENDLESS_CLEARED) + 1}"
    else:
        heading = f"RACE {ram[LEVEL] + 1} OF {len(COURSES)}"
    write_centered(FONT, 18, heading, (GOLD, INK), 1)
    write_centered(FONT, 30, course.name, (SALT, INK), 2)
    write_centered(FONT, 50, course.tagline, (HAZE, INK), 1)
    draw_course_map(course)
    draw_lineup(course)
    write_centered(FONT, 202, f"{course.laps} LAPS  ONLY 1ST PLACE GOES ON", (SKY, INK), 1)
    write_centered(FONT, 214, f"TIME {stopwatch(triple(ram, TIMER))}", (SLATE, INK), 1)


def split_line(ram: Memory, index: int) -> None:
    y = SPLIT_TOP + index * SPLIT_GAP
    write(FONT, 28, y, f"{index + 1} {COURSES[index].name}", THEMES[COURSES[index].theme].kerb, 1)
    text = stopwatch(triple(ram, SPLITS + index * SPLIT_SIZE))
    write(FONT, 228 - text_width(text, 1), y, text, SALT, 1)


def draw_win(ram: Memory) -> None:
    frame = ram[FRAME]
    draw_sky()
    draw_flat(frame)
    pyxel.rect(16, 8, SCREEN_WIDTH - 32, 144, NIGHT)
    pyxel.rectb(16, 8, SCREEN_WIDTH - 32, 144, DUSK)
    write_centered(FONT, 14, "CHAMPION OF THE FLATS", (GOLD, INK), 1)
    write_centered(FONT, 28, stopwatch(triple(ram, TIMER)), (SALT, DUSK), 2)
    write_centered(FONT, 50, "THE BRINEMARSHAL WALKS HOME", (SKY, INK), 1)
    for index in range(len(COURSES)):
        split_line(ram, index)
    stats = f"SAILS {word(ram, SAILS_FIRED)}  OVERTAKES {word(ram, OVERTAKES)}  RETRIES {ram[RETRIES]}"
    write_centered(FONT, 140, stats, (HAZE, INK), 1)
    scaled_sprite("Trophy", (SCREEN_WIDTH // 2, 176 - frame // 15 % 2), 2)
    sprite("Pell", SCREEN_WIDTH // 2 - 40, 168)
    if not ram[MODE_TIMER] and frame // 30 % 2 == 0:
        write_centered(FONT, 222, "PRESS ENTER", (GOLD, NIGHT), 1)
