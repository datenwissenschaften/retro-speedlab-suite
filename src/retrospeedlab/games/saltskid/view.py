import pyxel

from retrospeedlab.games.saltskid import story
from retrospeedlab.games.saltskid.camera import camera
from retrospeedlab.games.saltskid.cast import blit
from retrospeedlab.games.saltskid.codes import COUNTDOWN, CROWNED, ENDLESS_OVER, FINISH, INTRO, LOST, RACE, TITLE, WIN
from retrospeedlab.games.saltskid.course import Course
from retrospeedlab.games.saltskid.endless_screens import draw_endless_over
from retrospeedlab.games.saltskid.fxview import draw_particles, draw_popup, draw_trails, draw_wind
from retrospeedlab.games.saltskid.ground import ground_image
from retrospeedlab.games.saltskid.hud import draw_hud
from retrospeedlab.games.saltskid.layout import FLASH, FRAME, MODE, MODE_TIMER, SHAKE, SHOT
from retrospeedlab.games.saltskid.overlays import (
    draw_banner,
    draw_countdown,
    draw_crowned,
    draw_finish,
    draw_lesson,
    draw_lost,
)
from retrospeedlab.games.saltskid.palette import INK, PALETTE, SALT
from retrospeedlab.games.saltskid.racers import draw_player, draw_rivals, lift
from retrospeedlab.games.saltskid.screens import draw_intro, draw_win
from retrospeedlab.games.saltskid.sheet import install_sheet
from retrospeedlab.games.saltskid.skiff import load_skiff
from retrospeedlab.games.saltskid.stage import course_of
from retrospeedlab.games.saltskid.title import draw_title
from retrospeedlab.games.saltskid.tuning import HUD_HEIGHT, SCREEN_WIDTH, VIEW_HEIGHT
from retrospeedlab.games.shared.cutscene import draw_cutscene
from retrospeedlab.games.shared.palette import apply_palette
from retrospeedlab.games.shared.ram import Memory

SHAKE_STEP = 2
FLASH_ALPHA = 0.12


def load_assets() -> None:
    apply_palette(PALETTE)
    install_sheet()


def draw_world(ram: Memory, course: Course) -> None:
    pyxel.cls(INK)
    view = camera(ram)
    shaking = ram[SHAKE] and ram[FRAME] % 2
    shifted = (view[0] + (SHAKE_STEP if shaking else 0), view[1])
    pyxel.clip(0, HUD_HEIGHT, SCREEN_WIDTH, VIEW_HEIGHT)
    pyxel.blt(0, HUD_HEIGHT, ground_image(course), shifted[0], shifted[1], SCREEN_WIDTH, VIEW_HEIGHT)
    draw_trails(ram, shifted)
    draw_particles(ram, shifted)
    draw_rivals(ram, course, shifted)
    skiff = load_skiff(ram)
    draw_player(ram, skiff, shifted)
    draw_wind(ram)
    draw_popup(ram, skiff.px - shifted[0], skiff.py - shifted[1] + HUD_HEIGHT - lift(skiff))
    if ram[FLASH]:
        pyxel.dither(FLASH_ALPHA * ram[FLASH])
        pyxel.rect(0, HUD_HEIGHT, SCREEN_WIDTH, VIEW_HEIGHT, SALT)
        pyxel.dither(1.0)
    pyxel.clip()
    draw_hud(ram, course)
    draw_banner(ram, course)
    if ram[MODE] == RACE:
        draw_lesson(ram)


def draw(ram: bytes) -> None:
    mode = ram[MODE]
    if mode == TITLE:
        draw_title(ram)
        return
    if mode in story.CUTSCENES:
        draw_cutscene(story.CUTSCENES[mode], ram[SHOT], ram[MODE_TIMER], blit, story.CAPTION_INK)
        return
    if mode == WIN:
        draw_win(ram)
        return
    if mode == ENDLESS_OVER:
        draw_endless_over(ram)
        return
    course = course_of(ram)
    if mode == INTRO:
        draw_intro(ram, course)
        return
    draw_world(ram, course)
    if mode == COUNTDOWN:
        draw_countdown(ram)
    elif mode == FINISH:
        draw_finish(ram, course)
    elif mode == LOST:
        draw_lost(ram, course)
    elif mode == CROWNED:
        draw_crowned(ram, course)
