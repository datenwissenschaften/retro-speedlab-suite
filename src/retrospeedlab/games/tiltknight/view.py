from collections.abc import Callable

import pyxel

from retrospeedlab.games.shared.cutscene import draw_cutscene
from retrospeedlab.games.shared.palette import apply_palette
from retrospeedlab.games.shared.ram import Memory
from retrospeedlab.games.tiltknight import layout as at
from retrospeedlab.games.tiltknight import story
from retrospeedlab.games.tiltknight.actorsview import draw_actors
from retrospeedlab.games.tiltknight.cast import blit
from retrospeedlab.games.tiltknight.codes import DROP, FINALE, INTRO, LIFT, OVER, PLAY, PLUNGE, TITLE, WIN
from retrospeedlab.games.tiltknight.hud import draw_hud
from retrospeedlab.games.tiltknight.overlays import (
    draw_banner,
    draw_drop,
    draw_finale,
    draw_intro,
    draw_lesson,
    draw_lift,
    draw_plunge,
)
from retrospeedlab.games.tiltknight.palette import PALETTE
from retrospeedlab.games.tiltknight.screens import draw_over, draw_title, draw_win
from retrospeedlab.games.tiltknight.sheet import install_sheet
from retrospeedlab.games.tiltknight.tableview import draw_table

SHAKE_STEP = 2
SCREENS: dict[int, Callable[[Memory], None]] = {TITLE: draw_title, WIN: draw_win, OVER: draw_over}
OVERLAYS: dict[int, Callable[[Memory], None]] = {
    INTRO: draw_intro,
    PLUNGE: draw_plunge,
    PLAY: draw_lesson,
    LIFT: draw_lift,
    DROP: draw_drop,
    FINALE: draw_finale,
}


def load_assets() -> None:
    apply_palette(PALETTE)
    install_sheet()


def draw_world(ram: Memory) -> None:
    pyxel.camera((ram[at.FRAME] % 2 * 2 - 1) * SHAKE_STEP if ram[at.SHAKE] else 0, 0)
    draw_table(ram)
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
