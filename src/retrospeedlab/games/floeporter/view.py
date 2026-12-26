from collections.abc import Callable

import pyxel

from retrospeedlab.games.floeporter import layout as at
from retrospeedlab.games.floeporter import story
from retrospeedlab.games.floeporter.cast import blit
from retrospeedlab.games.floeporter.codes import CLEAR, FINALE, INTRO, MELT, OVER, TITLE, WIN
from retrospeedlab.games.floeporter.draw import sea
from retrospeedlab.games.floeporter.hud import draw_hud
from retrospeedlab.games.floeporter.overlays import draw_banner, draw_clear, draw_finale, draw_intro, draw_melt
from retrospeedlab.games.floeporter.palette import PALETTE
from retrospeedlab.games.floeporter.roomview import draw_room
from retrospeedlab.games.floeporter.screens import draw_over, draw_title, draw_win
from retrospeedlab.games.floeporter.sheet import install_sheet
from retrospeedlab.games.shared.cutscene import draw_cutscene
from retrospeedlab.games.shared.palette import apply_palette
from retrospeedlab.games.shared.ram import Memory

SHAKE_STEP = 2
SCREENS: dict[int, Callable[[Memory], None]] = {TITLE: draw_title, WIN: draw_win, OVER: draw_over}
OVERLAYS: dict[int, Callable[[Memory], None]] = {
    INTRO: draw_intro,
    CLEAR: draw_clear,
    FINALE: draw_finale,
    MELT: draw_melt,
}


def load_assets() -> None:
    apply_palette(PALETTE)
    install_sheet()


def draw_world(ram: bytes) -> None:
    sea(ram[at.FRAME])
    pyxel.camera((ram[at.FRAME] % 2 * 2 - 1) * SHAKE_STEP if ram[at.SHAKE] else 0, 0)
    draw_room(ram)
    pyxel.camera()
    draw_hud(ram)
    draw_banner(ram)


def draw(ram: bytes) -> None:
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
