from collections.abc import Callable

import pyxel

from retrospeedlab.games.fusehop import layout as at
from retrospeedlab.games.fusehop import story
from retrospeedlab.games.fusehop.actorsview import draw_actors
from retrospeedlab.games.fusehop.cast import blit
from retrospeedlab.games.fusehop.codes import CLEAR, COLLAPSE, FINALE, INTRO, LOST, OVER, TITLE, WIN
from retrospeedlab.games.fusehop.draw import cavern
from retrospeedlab.games.fusehop.fieldview import draw_field
from retrospeedlab.games.fusehop.hud import draw_hud
from retrospeedlab.games.fusehop.overlays import draw_banner, draw_clear, draw_collapse, draw_intro, draw_lost
from retrospeedlab.games.fusehop.palette import PALETTE
from retrospeedlab.games.fusehop.screens import draw_finale, draw_over, draw_title, draw_win
from retrospeedlab.games.fusehop.sheet import install_sheet
from retrospeedlab.games.shared.cutscene import draw_cutscene
from retrospeedlab.games.shared.palette import apply_palette
from retrospeedlab.games.shared.ram import Memory

SHAKE_STEP = 2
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


def draw_world(ram: Memory) -> None:
    cavern()
    pyxel.camera((ram[at.FRAME] % 2 * 2 - 1) * SHAKE_STEP if ram[at.SHAKE] else 0, 0)
    draw_field(ram)
    draw_actors(ram)
    pyxel.camera()
    draw_hud(ram)
    draw_banner(ram)


def draw(ram: Memory) -> None:
    mode = ram[at.MODE]
    if mode in SCREENS:
        SCREENS[mode](ram)
        return
    if mode in story.CUTSCENES:
        draw_cutscene(story.CUTSCENES[mode], ram[at.SHOT], ram[at.MODE_TIMER], blit, story.CAPTION_INK)
        return
    draw_world(ram)
    if mode in OVERLAYS:
        OVERLAYS[mode](ram)
