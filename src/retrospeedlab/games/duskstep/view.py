from collections.abc import Callable

import pyxel

from retrospeedlab.games.duskstep import layout as at
from retrospeedlab.games.duskstep import story
from retrospeedlab.games.duskstep.actorsview import draw_fox, draw_ghost, draw_magpie, draw_particles
from retrospeedlab.games.duskstep.bandview import draw_band
from retrospeedlab.games.duskstep.cast import blit
from retrospeedlab.games.duskstep.codes import CLEAR, DROP, FINALE, INTRO, LAYERS, LOST, OVER, TITLE, WIN
from retrospeedlab.games.duskstep.fox import camera
from retrospeedlab.games.duskstep.hud import draw_hud
from retrospeedlab.games.duskstep.overlays import draw_banner, draw_clear, draw_drop, draw_finale, draw_intro, draw_lost
from retrospeedlab.games.duskstep.palette import INK, PALETTE
from retrospeedlab.games.duskstep.screens import draw_over, draw_title, draw_win
from retrospeedlab.games.duskstep.sheet import install_sheet
from retrospeedlab.games.duskstep.stage import at_finale, in_endless, route_end
from retrospeedlab.games.duskstep.tuning import CHECKPOINT_EVERY, FOX_WIDTH, SCREEN_WIDTH, SEGMENT_WIDTH
from retrospeedlab.games.shared.cutscene import draw_cutscene
from retrospeedlab.games.shared.palette import apply_palette
from retrospeedlab.games.shared.ram import Memory, triple

SHAKE_STEP = 2
SCREENS: dict[int, Callable[[Memory], None]] = {TITLE: draw_title, WIN: draw_win, OVER: draw_over}
OVERLAYS: dict[int, Callable[[Memory], None]] = {
    INTRO: draw_intro,
    CLEAR: draw_clear,
    LOST: draw_lost,
    DROP: draw_drop,
    FINALE: draw_finale,
}
LAMP_SPAN = CHECKPOINT_EVERY * SEGMENT_WIDTH


def load_assets() -> None:
    apply_palette(PALETTE)
    install_sheet()


def lamps(ram: Memory, view: int) -> tuple[tuple[int, bool], ...]:
    first = max(1, view // LAMP_SPAN)
    passed = triple(ram, at.CHECKPOINT_SEGMENT) * SEGMENT_WIDTH
    spots = (number * LAMP_SPAN for number in range(first, first + SCREEN_WIDTH // LAMP_SPAN + 1))
    return tuple((x, x <= passed) for x in spots)


def postbox(ram: Memory) -> int | None:
    if in_endless(ram) or at_finale(ram):
        return None
    return route_end(ram) + FOX_WIDTH


def draw_world(ram: Memory) -> None:
    pyxel.cls(INK)
    view = camera(ram)
    shake = (ram[at.FRAME] % 2 * 2 - 1) * SHAKE_STEP if ram[at.SHAKE] else 0
    pyxel.camera(shake, 0)
    marks, end = lamps(ram, view), postbox(ram)
    for band in LAYERS:
        draw_band(ram, band, view, marks, end)
    if at_finale(ram):
        draw_magpie(ram)
    draw_ghost(ram)
    draw_fox(ram)
    draw_particles(ram)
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
