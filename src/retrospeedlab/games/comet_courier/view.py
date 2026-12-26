import pyxel

from retrospeedlab.games.comet_courier import layout as at
from retrospeedlab.games.comet_courier import story
from retrospeedlab.games.comet_courier.actors import (
    draw_boss,
    draw_foes,
    draw_gems,
    draw_markers,
    draw_popups,
    draw_shots,
    draw_sparks,
)
from retrospeedlab.games.comet_courier.backdrop import draw_backdrop, install_backdrop
from retrospeedlab.games.comet_courier.cast import blit
from retrospeedlab.games.comet_courier.codes import CLEAR, DEFEATED, GAME_OVER, INTRO, TITLE, WIN
from retrospeedlab.games.comet_courier.hero import draw_pip
from retrospeedlab.games.comet_courier.hud import draw_banners, draw_hud
from retrospeedlab.games.comet_courier.palette import PALETTE
from retrospeedlab.games.comet_courier.pip import load_pip
from retrospeedlab.games.comet_courier.scenery import draw_scenery
from retrospeedlab.games.comet_courier.screens import (
    draw_clear,
    draw_defeated,
    draw_endless_over,
    draw_game_over,
    draw_intro,
    draw_title,
    draw_win,
)
from retrospeedlab.games.comet_courier.sheet import install_sheet
from retrospeedlab.games.comet_courier.themes import THEMES
from retrospeedlab.games.comet_courier.world import stage_of
from retrospeedlab.games.shared.cutscene import draw_cutscene
from retrospeedlab.games.shared.palette import apply_palette
from retrospeedlab.games.shared.ram import word

SHAKE_STEP = 2


def load_assets() -> None:
    apply_palette(PALETTE)
    install_sheet()
    install_backdrop()


def draw_world(ram: bytes) -> None:
    stage = stage_of(ram)
    frame, camera = ram[at.FRAME], word(ram, at.CAMERA_X)
    pip = load_pip(ram)
    shake = ram[at.SHAKE]
    pyxel.camera((frame % 2 * 2 - 1) * SHAKE_STEP if shake else 0, (frame // 2 % 2 * 2 - 1) if shake else 0)
    draw_backdrop(THEMES[stage.theme], camera, frame)
    draw_scenery(ram, stage, THEMES[stage.theme], camera)
    draw_markers(ram, stage, camera, frame)
    draw_gems(ram, stage, camera, frame)
    draw_foes(ram, camera, frame)
    draw_boss(ram, stage, camera, frame)
    draw_shots(ram, camera, frame)
    draw_pip(ram, pip, camera, frame)
    draw_sparks(ram, camera)
    draw_popups(ram, camera)
    pyxel.camera()
    draw_banners(ram, stage, frame)
    draw_hud(ram, pip, frame)


def draw(ram: bytes) -> None:
    mode = ram[at.MODE]
    if mode == TITLE:
        draw_title(ram)
    elif mode in story.CUTSCENES:
        draw_cutscene(story.CUTSCENES[mode], ram[at.SHOT], ram[at.MODE_TIMER], blit, story.CAPTION_INK)
    elif mode == INTRO:
        draw_intro(ram, stage_of(ram))
    elif mode == WIN:
        draw_win(ram)
    elif mode == GAME_OVER and ram[at.ENDLESS]:
        draw_endless_over(ram)
    elif mode == GAME_OVER:
        draw_game_over(ram)
    else:
        draw_world(ram)
        if mode == CLEAR:
            draw_clear(ram)
        elif mode == DEFEATED:
            draw_defeated(ram)
