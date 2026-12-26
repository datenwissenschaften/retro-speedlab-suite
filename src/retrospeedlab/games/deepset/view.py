import pyxel

from retrospeedlab.games.deepset import layout as at
from retrospeedlab.games.deepset import story
from retrospeedlab.games.deepset.actors import draw_foes, draw_particles, draw_shots, draw_tam, draw_trail
from retrospeedlab.games.deepset.bossview import draw_queen, draw_queen_bar
from retrospeedlab.games.deepset.camera import camera_top
from retrospeedlab.games.deepset.cast import blit
from retrospeedlab.games.deepset.codes import CLEAR, ENDED, INTRO, TITLE, WIN
from retrospeedlab.games.deepset.endless_screens import draw_endless_over
from retrospeedlab.games.deepset.hud import draw_banner, draw_gauge, draw_hud, draw_lesson, draw_popups
from retrospeedlab.games.deepset.palette import INK, PALETTE
from retrospeedlab.games.deepset.scenery import draw_depth
from retrospeedlab.games.deepset.screens import draw_clear, draw_intro, draw_title, draw_win
from retrospeedlab.games.deepset.sheet import install_sheet
from retrospeedlab.games.deepset.tuning import PLAYFIELD_TOP, SCREEN_WIDTH, VIEW_HEIGHT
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
    camera = camera_top(ram)
    pyxel.cls(INK)
    pyxel.clip(0, PLAYFIELD_TOP, SCREEN_WIDTH, VIEW_HEIGHT)
    pyxel.camera(shake_x, shake_y)
    draw_depth(ram, camera, frame)
    draw_queen(ram, camera, frame)
    draw_foes(ram, camera, frame)
    draw_shots(ram, camera, frame)
    draw_trail(ram, camera)
    draw_tam(ram, camera, frame)
    draw_particles(ram, camera, frame)
    draw_popups(ram, camera, frame)
    pyxel.camera()
    draw_gauge(ram)
    draw_banner(ram)
    draw_queen_bar(ram)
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
    elif mode == ENDED:
        draw_endless_over(ram)
    else:
        draw_world(ram)
        if mode == CLEAR:
            draw_clear(ram)
