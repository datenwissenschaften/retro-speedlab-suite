import pyxel

from retrospeedlab.games.quilt_night import story
from retrospeedlab.games.quilt_night.actorsview import draw_actors
from retrospeedlab.games.quilt_night.cast import blit
from retrospeedlab.games.quilt_night.codes import CLEAR, FINALE, INTRO, LOST, OVER, TITLE, UNRAVEL, WIN
from retrospeedlab.games.quilt_night.fabric import field_fabric, install_fabric
from retrospeedlab.games.quilt_night.fieldview import draw_field
from retrospeedlab.games.quilt_night.hud import draw_hud
from retrospeedlab.games.quilt_night.layout import FRAME, MODE, MODE_TIMER, SHAKE, SHOT
from retrospeedlab.games.quilt_night.overlays import (
    draw_banner,
    draw_clear,
    draw_finale,
    draw_intro,
    draw_lost,
    draw_unravel,
)
from retrospeedlab.games.quilt_night.palette import GOLD, INK, PALETTE
from retrospeedlab.games.quilt_night.screens import draw_over, draw_title, draw_win
from retrospeedlab.games.quilt_night.sheet import install_sheet
from retrospeedlab.games.quilt_night.stage import current_quilt
from retrospeedlab.games.quilt_night.tuning import FIELD_HEIGHT, FIELD_LEFT, FIELD_TOP, FIELD_WIDTH, FINALE_FRAMES
from retrospeedlab.games.shared.cutscene import draw_cutscene
from retrospeedlab.games.shared.palette import apply_palette
from retrospeedlab.games.shared.ram import Memory

SHAKE_STEP = 2


def load_assets() -> None:
    apply_palette(PALETTE)
    install_sheet()
    install_fabric()


def draw_dawn_sewing(ram: Memory, pattern: int) -> None:
    sewn = (FINALE_FRAMES - ram[MODE_TIMER]) * FIELD_HEIGHT // FINALE_FRAMES
    pyxel.blt(FIELD_LEFT, FIELD_TOP, field_fabric(pattern), 0, 0, FIELD_WIDTH, sewn)
    pyxel.line(FIELD_LEFT, FIELD_TOP + sewn, FIELD_LEFT + FIELD_WIDTH - 1, FIELD_TOP + sewn, GOLD)


def draw_world(ram: Memory) -> None:
    quilt = current_quilt(ram)
    pyxel.cls(INK)
    shake = (ram[FRAME] % 2 * 2 - 1) * SHAKE_STEP if ram[SHAKE] else 0
    pyxel.camera(shake, 0)
    draw_field(ram, quilt)
    if ram[MODE] == FINALE:
        draw_dawn_sewing(ram, quilt.pattern)
    draw_actors(ram)
    pyxel.camera()
    draw_hud(ram, quilt)
    draw_banner(ram)
    mode = ram[MODE]
    if mode == INTRO:
        draw_intro(ram, quilt)
    elif mode == LOST:
        draw_lost(ram)
    elif mode == UNRAVEL:
        draw_unravel()
    elif mode == CLEAR:
        draw_clear(ram, quilt)
    elif mode == FINALE:
        draw_finale(ram)


def draw(ram: Memory) -> None:
    mode = ram[MODE]
    if mode in story.CUTSCENES:
        draw_cutscene(story.CUTSCENES[mode], ram[SHOT], ram[MODE_TIMER], blit, story.CAPTION_INK)
    elif mode == TITLE:
        draw_title(ram)
    elif mode == WIN:
        draw_win(ram)
    elif mode == OVER:
        draw_over(ram)
    else:
        draw_world(ram)
