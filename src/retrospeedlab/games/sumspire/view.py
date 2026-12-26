import pyxel

from retrospeedlab.games.shared.cutscene import draw_cutscene
from retrospeedlab.games.shared.palette import apply_palette
from retrospeedlab.games.sumspire import story
from retrospeedlab.games.sumspire.actors import draw_actors, draw_popups, draw_sparks
from retrospeedlab.games.sumspire.cast import blit
from retrospeedlab.games.sumspire.codes import CLEAR, DEFEATED, ENDLESS_OVER, GAME_OVER, INTRO, TITLE, WIN
from retrospeedlab.games.sumspire.glub import load_glub
from retrospeedlab.games.sumspire.hero_view import draw_glub
from retrospeedlab.games.sumspire.hud import draw_banner, draw_hud
from retrospeedlab.games.sumspire.layout import FLASH, FRAME, MODE, MODE_TIMER, SHAKE, SHOT
from retrospeedlab.games.sumspire.palette import PALETTE, WHITE
from retrospeedlab.games.sumspire.scenery import draw_scenery
from retrospeedlab.games.sumspire.screens import (
    draw_clear,
    draw_defeated,
    draw_endless_over,
    draw_game_over,
    draw_intro,
    draw_title,
    draw_win,
)
from retrospeedlab.games.sumspire.sheet import install_sheet
from retrospeedlab.games.sumspire.tuning import PLAYFIELD_TOP, SCREEN_WIDTH, VIEW_HEIGHT
from retrospeedlab.games.sumspire.world import floor_of, tower_of

SHAKE_STEP = 2
FLASH_DITHER = 0.5
SCREENS = {
    TITLE: draw_title,
    INTRO: draw_intro,
    WIN: draw_win,
    GAME_OVER: draw_game_over,
    ENDLESS_OVER: draw_endless_over,
}
OVERLAYS = {CLEAR: draw_clear, DEFEATED: draw_defeated}


def load_assets() -> None:
    apply_palette(PALETTE)
    install_sheet()


def shaken(ram: bytes) -> None:
    if not ram[SHAKE]:
        pyxel.camera()
        return
    frame = ram[FRAME]
    pyxel.camera((frame % 2 * 2 - 1) * SHAKE_STEP, frame // 2 % 2 * 2 - 1)


def draw_world(ram: bytes) -> None:
    tower, floor = tower_of(ram), floor_of(ram)
    glub = load_glub(ram)
    shaken(ram)
    draw_scenery(ram, floor, tower.theme)
    draw_actors(ram, glub)
    draw_glub(ram, glub)
    draw_sparks(ram)
    draw_popups(ram)
    pyxel.camera()
    if ram[FLASH]:
        pyxel.dither(FLASH_DITHER)
        pyxel.rect(0, PLAYFIELD_TOP, SCREEN_WIDTH, VIEW_HEIGHT, WHITE)
        pyxel.dither(1.0)
    draw_hud(ram, tower, glub.size)
    draw_banner(ram)


def draw(ram: bytes) -> None:
    mode = ram[MODE]
    if mode in story.CUTSCENES:
        draw_cutscene(story.CUTSCENES[mode], ram[SHOT], ram[MODE_TIMER], blit, story.CAPTION_INK)
        return
    if mode in SCREENS:
        SCREENS[mode](ram)
        return
    draw_world(ram)
    if mode in OVERLAYS:
        OVERLAYS[mode](ram)
