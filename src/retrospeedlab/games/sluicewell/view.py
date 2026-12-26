from collections.abc import Callable

import pyxel

from retrospeedlab.games.shared.cutscene import draw_cutscene
from retrospeedlab.games.shared.palette import apply_palette
from retrospeedlab.games.shared.ram import Memory
from retrospeedlab.games.sluicewell import layout as at
from retrospeedlab.games.sluicewell import story
from retrospeedlab.games.sluicewell.cast import blit
from retrospeedlab.games.sluicewell.codes import (
    BUBBLE,
    CLEAR,
    CONFETTI,
    DROPLET,
    DUST,
    FINALE,
    INTRO,
    JAM,
    OVER,
    SPARK,
    TITLE,
    WIN,
)
from retrospeedlab.games.sluicewell.draw import masonry
from retrospeedlab.games.sluicewell.overlays import (
    draw_banner,
    draw_clear,
    draw_finale,
    draw_intro,
    draw_jam,
    draw_lesson,
)
from retrospeedlab.games.sluicewell.palette import BRICK, FOAM, HEATHER, MIST, MOSS, PALETTE, SAND, SPRAY
from retrospeedlab.games.sluicewell.panels import draw_left, draw_right
from retrospeedlab.games.sluicewell.screens import draw_over, draw_title, draw_win
from retrospeedlab.games.sluicewell.sheet import install_sheet
from retrospeedlab.games.sluicewell.tuning import WELL_HEIGHT, WELL_LEFT, WELL_TOP, WELL_WIDTH
from retrospeedlab.games.sluicewell.wellview import draw_well

SHAKE_STEP = 2
CONFETTI_COLORS = (SAND, SPRAY, BRICK, MOSS, HEATHER, FOAM)
PARTICLE_COLORS = {SPARK: SAND, DROPLET: SPRAY, BUBBLE: FOAM, DUST: MIST}
SCREENS: dict[int, Callable[[Memory], None]] = {TITLE: draw_title, WIN: draw_win, OVER: draw_over}
OVERLAYS: dict[int, Callable[[Memory], None]] = {
    INTRO: draw_intro,
    JAM: draw_jam,
    CLEAR: draw_clear,
    FINALE: draw_finale,
}


def load_assets() -> None:
    apply_palette(PALETTE)
    install_sheet()


def particle_color(kind: int, slot: int) -> int:
    if kind == CONFETTI:
        return CONFETTI_COLORS[slot % len(CONFETTI_COLORS)]
    return PARTICLE_COLORS[kind] if kind in PARTICLE_COLORS else FOAM


def draw_particles(ram: Memory) -> None:
    for slot in range(at.PARTICLE_SLOTS):
        base = at.PARTICLES + slot * at.PARTICLE_SIZE
        if not ram[base + at.PARTICLE_LIFE]:
            continue
        kind, x, y = ram[base + at.PARTICLE_KIND], ram[base + at.PARTICLE_X], ram[base + at.PARTICLE_Y]
        if kind == BUBBLE:
            pyxel.circb(x, y, 1, FOAM)
        else:
            pyxel.rect(x, y, 2, 2, particle_color(kind, slot))


def draw_world(ram: Memory) -> None:
    masonry()
    draw_left(ram)
    draw_right(ram)
    pyxel.camera((ram[at.FRAME] % 2 * 2 - 1) * SHAKE_STEP if ram[at.SHAKE] else 0, 0)
    draw_well(ram)
    pyxel.clip(WELL_LEFT, WELL_TOP, WELL_WIDTH, WELL_HEIGHT)
    draw_particles(ram)
    pyxel.clip()
    pyxel.camera()
    draw_banner(ram)
    draw_lesson(ram)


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
