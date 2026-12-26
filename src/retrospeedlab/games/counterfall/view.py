import pyxel

from retrospeedlab.games.counterfall import layout as at
from retrospeedlab.games.counterfall import story
from retrospeedlab.games.counterfall.actors import (
    draw_ballast,
    draw_boss,
    draw_cogs,
    draw_kit,
    draw_particles,
    draw_saws,
    draw_trail,
)
from retrospeedlab.games.counterfall.cast import blit
from retrospeedlab.games.counterfall.codes import CLEAR, INTRO, OVER, TITLE, WIN
from retrospeedlab.games.counterfall.endless_screens import draw_endless_clear, draw_endless_intro, draw_over
from retrospeedlab.games.counterfall.hud import draw_banner, draw_boss_bar, draw_hud, draw_lesson
from retrospeedlab.games.counterfall.palette import INK, PALETTE
from retrospeedlab.games.counterfall.scenery import draw_room
from retrospeedlab.games.counterfall.screens import draw_clear, draw_intro, draw_title, draw_win
from retrospeedlab.games.counterfall.sheet import install_sheet
from retrospeedlab.games.counterfall.tuning import PLAYFIELD_TOP, ROOM_HEIGHT, ROOM_WIDTH
from retrospeedlab.games.shared.cutscene import draw_cutscene
from retrospeedlab.games.shared.palette import apply_palette

SHAKE_STEP = 2


def load_assets() -> None:
    apply_palette(PALETTE)
    install_sheet()


def draw_world(ram: bytes) -> None:
    frame = ram[at.FRAME]
    shaking = ram[at.SHAKE]
    shake_x = (frame % 2 * 2 - 1) * SHAKE_STEP if shaking else 0
    shake_y = (frame // 2 % 2 * 2 - 1) if shaking else 0
    pyxel.cls(INK)
    pyxel.clip(0, PLAYFIELD_TOP, ROOM_WIDTH, ROOM_HEIGHT)
    pyxel.camera(shake_x, shake_y)
    draw_room(ram, PLAYFIELD_TOP, frame)
    draw_saws(ram, PLAYFIELD_TOP, frame)
    draw_ballast(ram, PLAYFIELD_TOP)
    draw_boss(ram, PLAYFIELD_TOP, frame)
    draw_cogs(ram, PLAYFIELD_TOP, frame)
    draw_trail(ram, PLAYFIELD_TOP)
    draw_kit(ram, PLAYFIELD_TOP, frame)
    draw_particles(ram, PLAYFIELD_TOP, frame)
    pyxel.camera()
    draw_banner(ram)
    draw_boss_bar(ram)
    pyxel.clip()
    draw_hud(ram)
    draw_lesson(ram)


def draw_intro_screen(ram: bytes) -> None:
    if ram[at.ENDLESS]:
        draw_endless_intro(ram)
        return
    draw_intro(ram)


def draw_play_screen(ram: bytes) -> None:
    draw_world(ram)
    if ram[at.MODE] != CLEAR:
        return
    if ram[at.ENDLESS]:
        draw_endless_clear(ram)
        return
    draw_clear(ram)


SCREENS = {TITLE: draw_title, INTRO: draw_intro_screen, WIN: draw_win, OVER: draw_over}


def draw(ram: bytes) -> None:
    mode = ram[at.MODE]
    if mode in story.CUTSCENES:
        draw_cutscene(story.CUTSCENES[mode], ram[at.SHOT], ram[at.MODE_TIMER], blit, story.CAPTION_INK)
        return
    if mode in SCREENS:
        SCREENS[mode](ram)
        return
    draw_play_screen(ram)
