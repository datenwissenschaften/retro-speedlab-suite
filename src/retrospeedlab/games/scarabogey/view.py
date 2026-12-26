import pyxel

from retrospeedlab.games.scarabogey import story
from retrospeedlab.games.scarabogey.ballview import draw_ball
from retrospeedlab.games.scarabogey.camera import camera_top
from retrospeedlab.games.scarabogey.cast import blit
from retrospeedlab.games.scarabogey.codes import CROWNED, ENDLESS_OVER, INTRO, ROLL, SPLASH, SUNK, TITLE, WIN
from retrospeedlab.games.scarabogey.endless_screens import draw_endless_over
from retrospeedlab.games.scarabogey.fieldview import draw_flag, draw_ground, draw_motion, draw_offscreen_flag
from retrospeedlab.games.scarabogey.fxview import draw_particles, draw_popup, draw_trail
from retrospeedlab.games.scarabogey.hole import Hole
from retrospeedlab.games.scarabogey.hud import draw_hud
from retrospeedlab.games.scarabogey.layout import FLASH, FRAME, MODE, MODE_TIMER, SHAKE, SHOT
from retrospeedlab.games.scarabogey.overlays import draw_banner, draw_crowned
from retrospeedlab.games.scarabogey.palette import CREAM, PALETTE
from retrospeedlab.games.scarabogey.screens import draw_intro, draw_win
from retrospeedlab.games.scarabogey.sheet import install_sheet
from retrospeedlab.games.scarabogey.stage import hole_of
from retrospeedlab.games.scarabogey.title import draw_title
from retrospeedlab.games.scarabogey.tuning import HUD_HEIGHT, SCREEN_WIDTH, VIEW_HEIGHT
from retrospeedlab.games.shared.cutscene import draw_cutscene
from retrospeedlab.games.shared.palette import apply_palette
from retrospeedlab.games.shared.ram import Memory

SHAKE_STEP = 2
FLASH_ALPHA = 0.14
TRAILED = frozenset({ROLL, SPLASH, SUNK, CROWNED})


def load_assets() -> None:
    apply_palette(PALETTE)
    install_sheet()


def draw_world(ram: Memory, hole: Hole) -> None:
    top = camera_top(ram, hole)
    left = SHAKE_STEP if ram[SHAKE] and ram[FRAME] % 2 else 0
    frame = ram[FRAME]
    pyxel.clip(0, HUD_HEIGHT, SCREEN_WIDTH, VIEW_HEIGHT)
    draw_ground(hole, left, top)
    draw_motion(hole, frame, left, top)
    if ram[MODE] in TRAILED:
        draw_trail(ram, left, top)
    draw_flag(hole, frame, left, top)
    draw_ball(ram, hole, left, top)
    draw_particles(ram, left, top)
    draw_popup(ram, left, top)
    draw_offscreen_flag(hole, frame, top)
    if ram[FLASH]:
        pyxel.dither(FLASH_ALPHA * ram[FLASH])
        pyxel.rect(0, HUD_HEIGHT, SCREEN_WIDTH, VIEW_HEIGHT, CREAM)
        pyxel.dither(1.0)
    pyxel.clip()
    draw_hud(ram, hole)
    draw_banner(ram, hole)


def draw(ram: bytes) -> None:
    mode = ram[MODE]
    if mode == TITLE:
        draw_title(ram)
    elif mode in story.CUTSCENES:
        draw_cutscene(story.CUTSCENES[mode], ram[SHOT], ram[MODE_TIMER], blit, story.CAPTION_INK)
    elif mode == WIN:
        draw_win(ram)
    elif mode == ENDLESS_OVER:
        draw_endless_over(ram)
    elif mode == INTRO:
        draw_intro(ram)
    else:
        draw_world(ram, hole_of(ram))
        if mode == CROWNED:
            draw_crowned(ram)
