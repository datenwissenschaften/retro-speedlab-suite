import pyxel

from retrospeedlab.games.cinderhook import layout as at
from retrospeedlab.games.cinderhook import story
from retrospeedlab.games.cinderhook.actors import draw_flick, draw_rope, draw_trail
from retrospeedlab.games.cinderhook.backdrop import draw_backdrop, draw_rain, install_backdrop
from retrospeedlab.games.cinderhook.boss_art import draw_boss, draw_drops
from retrospeedlab.games.cinderhook.cast import blit
from retrospeedlab.games.cinderhook.codes import CLEAR, INTRO, OVER, TITLE, WIN
from retrospeedlab.games.cinderhook.courses import current_course
from retrospeedlab.games.cinderhook.endless_screens import draw_over
from retrospeedlab.games.cinderhook.hazard_art import draw_drips, draw_streams, draw_vents
from retrospeedlab.games.cinderhook.hud import draw_banner, draw_boss_bar, draw_hud, draw_lesson, draw_offscreen_marker
from retrospeedlab.games.cinderhook.palette import INK, PALETTE
from retrospeedlab.games.cinderhook.props import draw_anchors, draw_braziers, draw_spools
from retrospeedlab.games.cinderhook.scenery import draw_goal, draw_tiles, level_cells
from retrospeedlab.games.cinderhook.screens import draw_clear, draw_intro, draw_title, draw_win
from retrospeedlab.games.cinderhook.sheet import install_sheet
from retrospeedlab.games.cinderhook.sparks import draw_particles, draw_popups
from retrospeedlab.games.cinderhook.stages import in_boss_stage
from retrospeedlab.games.cinderhook.themes import THEMES
from retrospeedlab.games.cinderhook.tuning import PLAYFIELD_TOP, SCREEN_WIDTH, VIEW_HEIGHT
from retrospeedlab.games.shared.cutscene import draw_cutscene
from retrospeedlab.games.shared.palette import apply_palette
from retrospeedlab.games.shared.ram import word

SHAKE_STEP = 2


def load_assets() -> None:
    apply_palette(PALETTE)
    install_sheet()
    install_backdrop()


def draw_stage(ram: bytes, camera: int, frame: int) -> None:
    course, theme = current_course(ram), THEMES[ram[at.STAGE]]
    clock = word(ram, at.STAGE_CLOCK)
    draw_backdrop(theme, camera, frame)
    draw_vents(course, clock, camera)
    draw_tiles(level_cells(ram), theme, camera)
    draw_goal(ram, course, camera, frame)
    draw_braziers(ram, course, camera, frame)
    draw_spools(ram, course, camera, frame)
    draw_anchors(ram, course, camera, frame)
    draw_streams(course, clock, camera)
    draw_drips(course, clock, camera)
    if in_boss_stage(ram):
        draw_boss(ram, camera, frame)
        draw_drops(ram, camera)
    draw_trail(ram, camera)
    draw_rope(ram, course, camera, frame)
    draw_flick(ram, camera, frame)
    draw_particles(ram, camera)
    draw_popups(ram, camera)
    draw_rain(theme, frame)


def draw_world(ram: bytes) -> None:
    frame, camera = ram[at.FRAME], word(ram, at.CAMERA_X)
    shaking = ram[at.SHAKE]
    shake_x = (frame % 2 * 2 - 1) * SHAKE_STEP if shaking else 0
    shake_y = (frame // 2 % 2 * 2 - 1) if shaking else 0
    pyxel.cls(INK)
    pyxel.clip(0, PLAYFIELD_TOP, SCREEN_WIDTH, VIEW_HEIGHT)
    pyxel.camera(shake_x, shake_y)
    draw_stage(ram, camera, frame)
    pyxel.camera()
    draw_offscreen_marker(ram, camera)
    draw_banner(ram)
    draw_boss_bar(ram)
    pyxel.clip()
    draw_hud(ram)
    draw_lesson(ram)


def draw(ram: bytes) -> None:
    mode = ram[at.MODE]
    if mode in story.CUTSCENES:
        draw_cutscene(story.CUTSCENES[mode], ram[at.SHOT], ram[at.MODE_TIMER], blit, story.CAPTION_INK)
    elif mode == TITLE:
        draw_title(ram)
    elif mode == INTRO:
        draw_intro(ram)
    elif mode == WIN:
        draw_win(ram)
    elif mode == OVER:
        draw_over(ram)
    else:
        draw_world(ram)
        if mode == CLEAR:
            draw_clear(ram)
