from collections.abc import Callable

import pyxel

from retrospeedlab.games.shared.cutscene import draw_cutscene
from retrospeedlab.games.shared.palette import apply_palette
from retrospeedlab.games.shared.ram import Memory, word
from retrospeedlab.games.windrung import layout as at
from retrospeedlab.games.windrung import story
from retrospeedlab.games.windrung.actorsview import draw_balloon, draw_particles
from retrospeedlab.games.windrung.balloon import balloon_point, wind_at
from retrospeedlab.games.windrung.cast import blit
from retrospeedlab.games.windrung.codes import CLEAR, COLLAPSE, FINALE, INTRO, LOST, OVER, TITLE, WIN
from retrospeedlab.games.windrung.field import camera_x, mailbox_tile
from retrospeedlab.games.windrung.fieldview import draw_backdrop, draw_course, draw_streaks, draw_stripes
from retrospeedlab.games.windrung.hud import draw_lesson, draw_strip, draw_top
from retrospeedlab.games.windrung.overlays import draw_banner, draw_clear, draw_collapse, draw_intro, draw_lost
from retrospeedlab.games.windrung.palette import GOLD, INK, PALETTE
from retrospeedlab.games.windrung.screens import draw_finale, draw_over, draw_title, draw_win
from retrospeedlab.games.windrung.sheet import install_sheet
from retrospeedlab.games.windrung.stage import current_course
from retrospeedlab.games.windrung.themes import theme_of
from retrospeedlab.games.windrung.tuning import FIELD_HEIGHT, FIELD_TOP, HALF_TILE, LAYER_ROWS, LAYERS, TILE, VIEW_WIDTH

SHAKE_STEP = 2
POINTER_MARGIN = 3
SCREENS: dict[int, Callable[[Memory], None]] = {TITLE: draw_title, WIN: draw_win, OVER: draw_over, FINALE: draw_finale}
OVERLAYS: dict[int, Callable[[Memory], None]] = {
    INTRO: draw_intro,
    LOST: draw_lost,
    COLLAPSE: draw_collapse,
    CLEAR: draw_clear,
}


def load_assets() -> None:
    apply_palette(PALETTE)
    install_sheet()


def draw_pointer(ram: Memory, left: int) -> None:
    column, row = mailbox_tile(current_course(ram))
    x, y = column * TILE + HALF_TILE - left, FIELD_TOP + row * TILE + HALF_TILE
    if 0 <= x < VIEW_WIDTH or ram[at.FRAME] // 8 % 2:
        return
    edge = POINTER_MARGIN if x < 0 else VIEW_WIDTH - POINTER_MARGIN
    tip = -1 if x < 0 else 1
    pyxel.tri(edge, y, edge - tip * 7, y - 5, edge - tip * 7, y + 5, GOLD)
    pyxel.trib(edge, y, edge - tip * 7, y - 5, edge - tip * 7, y + 5, INK)


def draw_world(ram: Memory) -> None:
    course = current_course(ram)
    theme = theme_of(course.theme)
    x, y = balloon_point(ram)
    left = camera_x(course, x)
    clock = word(ram, at.COURSE_CLOCK)
    winds = [wind_at(ram, course, layer * TILE * LAYER_ROWS) for layer in range(LAYERS)]
    shake = (ram[at.FRAME] % 2 * 2 - 1) * SHAKE_STEP if ram[at.SHAKE] else 0
    pyxel.clip(0, FIELD_TOP, VIEW_WIDTH, FIELD_HEIGHT)
    pyxel.camera(0, -FIELD_TOP)
    draw_stripes(theme)
    draw_backdrop(theme, left, clock)
    pyxel.camera(left + shake, -FIELD_TOP)
    draw_streaks(course, winds, theme, left, clock)
    draw_course(course, theme, left, clock, ram[at.FRAME])
    draw_balloon(ram)
    draw_particles(ram)
    pyxel.camera()
    draw_pointer(ram, left)
    pyxel.clip()
    draw_top(ram)
    draw_strip(ram, winds, y)
    draw_banner(ram)
    draw_lesson(ram)


def draw(ram: Memory) -> None:
    mode = ram[at.MODE]
    if mode in story.CUTSCENES:
        draw_cutscene(story.CUTSCENES[mode], ram[at.SHOT], ram[at.MODE_TIMER], blit, story.CAPTION_INK)
        return
    if mode in SCREENS:
        SCREENS[mode](ram)
        return
    draw_world(ram)
    if mode in OVERLAYS:
        OVERLAYS[mode](ram)
