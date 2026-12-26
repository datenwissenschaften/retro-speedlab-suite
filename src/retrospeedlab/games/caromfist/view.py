from collections.abc import Callable

import pyxel

from retrospeedlab.games.caromfist import layout as at
from retrospeedlab.games.caromfist import story
from retrospeedlab.games.caromfist.actorsview import draw_actors
from retrospeedlab.games.caromfist.cast import blit
from retrospeedlab.games.caromfist.codes import CLEAR, DOWN, FINALE, INTRO, OVER, TITLE, WIN, WRECKED
from retrospeedlab.games.caromfist.hud import draw_hud
from retrospeedlab.games.caromfist.overlays import (
    draw_banner,
    draw_clear,
    draw_down,
    draw_finale,
    draw_go,
    draw_intro,
    draw_particles,
    draw_popups,
    draw_wrecked,
)
from retrospeedlab.games.caromfist.palette import PALETTE
from retrospeedlab.games.caromfist.scenery import gates, street_scene
from retrospeedlab.games.caromfist.screens import draw_over, draw_title, draw_win
from retrospeedlab.games.caromfist.sheet import install_sheet
from retrospeedlab.games.caromfist.stage import theme
from retrospeedlab.games.shared.cutscene import draw_cutscene
from retrospeedlab.games.shared.palette import apply_palette
from retrospeedlab.games.shared.ram import Memory, word

SHAKE_STEP = 2
SCREENS: dict[int, Callable[[Memory], None]] = {TITLE: draw_title, WIN: draw_win, OVER: draw_over}
OVERLAYS: dict[int, Callable[[Memory], None]] = {
    INTRO: draw_intro,
    DOWN: draw_down,
    WRECKED: draw_wrecked,
    CLEAR: draw_clear,
    FINALE: draw_finale,
}


def load_assets() -> None:
    apply_palette(PALETTE)
    install_sheet()


def draw_world(ram: bytes) -> None:
    pyxel.camera((ram[at.FRAME] % 2 * 2 - 1) * SHAKE_STEP if ram[at.SHAKE] else 0, 0)
    street_scene(word(ram, at.STREET), ram[at.FRAME], theme(ram))
    if ram[at.ENGAGED]:
        gates()
    draw_actors(ram)
    draw_particles(ram)
    draw_popups(ram)
    pyxel.camera()
    draw_hud(ram)
    draw_banner(ram)
    draw_go(ram)


def draw(ram: bytes) -> None:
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
