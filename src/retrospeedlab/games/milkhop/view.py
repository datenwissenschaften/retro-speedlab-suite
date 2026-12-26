from collections.abc import Callable

import pyxel

from retrospeedlab.games.milkhop import layout as at
from retrospeedlab.games.milkhop import story
from retrospeedlab.games.milkhop.actorsview import draw_mila, draw_particles, draw_reversal, reversal_jolt
from retrospeedlab.games.milkhop.cast import blit
from retrospeedlab.games.milkhop.codes import CLEAR, FINALE, INTRO, LOST, OVER, SPILL, TITLE, WIN
from retrospeedlab.games.milkhop.fieldview import Street, draw_street
from retrospeedlab.games.milkhop.hud import draw_hud
from retrospeedlab.games.milkhop.overlays import draw_banner, draw_clear, draw_finale, draw_intro, draw_lost, draw_spill
from retrospeedlab.games.milkhop.palette import INK, PALETTE
from retrospeedlab.games.milkhop.screens import draw_over, draw_title, draw_win
from retrospeedlab.games.milkhop.sheet import install_sheet
from retrospeedlab.games.milkhop.stage import cleared, current_district, generated, in_endless, order_column, order_row
from retrospeedlab.games.milkhop.traffic import offset
from retrospeedlab.games.milkhop.tuning import ENDLESS_CLEAR_FRAMES, FIELD_TOP, NORTH_QUAY, ROWS, SCREEN_WIDTH, TILE
from retrospeedlab.games.shared.cutscene import draw_cutscene
from retrospeedlab.games.shared.palette import apply_palette
from retrospeedlab.games.shared.ram import Memory, word

SHAKE_STEP = 2
SCROLL_ROWS = ROWS - 1
SCREENS: dict[int, Callable[[Memory], None]] = {TITLE: draw_title, WIN: draw_win, OVER: draw_over}
OVERLAYS: dict[int, Callable[[Memory], None]] = {
    INTRO: draw_intro,
    CLEAR: draw_clear,
    LOST: draw_lost,
    SPILL: draw_spill,
    FINALE: draw_finale,
}


def load_assets() -> None:
    apply_palette(PALETTE)
    install_sheet()


def scroll(ram: Memory) -> int:
    if ram[at.MODE] != CLEAR or not in_endless(ram):
        return 0
    done = ENDLESS_CLEAR_FRAMES - ram[at.MODE_TIMER]
    return SCROLL_ROWS * TILE * done // ENDLESS_CLEAR_FRAMES


def live_street(ram: Memory, top: int) -> Street:
    district = current_district(ram)
    offsets = tuple(offset(ram, row) for row in range(ROWS))
    door = None if ram[at.MODE] in (CLEAR, FINALE) else (order_row(ram), order_column(ram))
    return Street(district, offsets, word(ram, at.CLOCK), bool(ram[at.REVERSED]), top, door)


def next_street(ram: Memory, top: int) -> Street:
    district = generated(word(ram, at.RUN_SEED), cleared(ram) + 1)
    return Street(district, (0,) * ROWS, 0, False, top, (NORTH_QUAY, district.orders[0]))


def draw_streets(ram: Memory, shift: int) -> None:
    pyxel.clip(0, FIELD_TOP, SCREEN_WIDTH, ROWS * TILE)
    draw_street(live_street(ram, FIELD_TOP + shift), ram[at.FRAME])
    if shift:
        draw_street(next_street(ram, FIELD_TOP + shift - SCROLL_ROWS * TILE), ram[at.FRAME])
    pyxel.clip()


def draw_world(ram: Memory) -> None:
    pyxel.cls(INK)
    draw_hud(ram)
    shift = scroll(ram)
    shake = (ram[at.FRAME] % 2 * 2 - 1) * SHAKE_STEP if ram[at.SHAKE] else 0
    pyxel.camera(shake + reversal_jolt(ram), 0)
    draw_streets(ram, shift)
    draw_reversal(ram, current_district(ram), FIELD_TOP)
    draw_mila(ram, FIELD_TOP + shift)
    draw_particles(ram)
    pyxel.camera()
    draw_banner(ram)


def draw(ram: Memory) -> None:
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
