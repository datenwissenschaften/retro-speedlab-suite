from collections.abc import Callable

import pyxel

from retrospeedlab.games.hailward import layout as at
from retrospeedlab.games.hailward import story
from retrospeedlab.games.hailward.actorsview import (
    draw_floes,
    draw_hail,
    draw_lane,
    draw_particles,
    draw_popups,
    draw_thunderhead,
)
from retrospeedlab.games.hailward.beam import aim, beam_of
from retrospeedlab.games.hailward.cast import blit
from retrospeedlab.games.hailward.codes import CLEAR, FINALE, INTRO, LOST, OVER, TITLE, WIN
from retrospeedlab.games.hailward.crownview import draw_crown
from retrospeedlab.games.hailward.hud import draw_hud
from retrospeedlab.games.hailward.overlays import draw_banner, draw_clear, draw_finale, draw_intro, draw_lost
from retrospeedlab.games.hailward.palette import PALETTE
from retrospeedlab.games.hailward.props import draw_fog
from retrospeedlab.games.hailward.scene import draw_backdrop, draw_light, draw_shore, draw_weather
from retrospeedlab.games.hailward.screens import draw_over, draw_title, draw_win
from retrospeedlab.games.hailward.sheet import install_sheet
from retrospeedlab.games.hailward.sky import draw_bolt, flash_sky
from retrospeedlab.games.hailward.stage import current_wave
from retrospeedlab.games.hailward.storm import thunder_x
from retrospeedlab.games.hailward.tuning import FINALE_FRAMES
from retrospeedlab.games.shared.cutscene import draw_cutscene
from retrospeedlab.games.shared.palette import apply_palette
from retrospeedlab.games.shared.ram import Memory, signed_byte, word

SHAKE_STEP = 2
KNOT_WARNING = 20
SCREENS: dict[int, Callable[[Memory], None]] = {TITLE: draw_title, WIN: draw_win, OVER: draw_over}
OVERLAYS: dict[int, Callable[[Memory], None]] = {
    INTRO: draw_intro,
    CLEAR: draw_clear,
    LOST: draw_lost,
    FINALE: draw_finale,
}


def load_assets() -> None:
    apply_palette(PALETTE)
    install_sheet()


def draw_storm(ram: Memory, clock: int) -> None:
    wave = current_wave(ram)
    flash_sky(ram[at.BOLT])
    draw_bolt(ram[at.BOLT_X], ram[at.BOLT])
    if wave.piece.knot_every:
        draw_thunderhead(thunder_x(ram), clock, ram[at.THUNDER_TIMER] < KNOT_WARNING)
    if not wave.piece.crown:
        return
    fading = ram[at.MODE] == FINALE
    if fading and ram[at.MODE_TIMER] < FINALE_FRAMES // 2:
        return
    pyxel.dither((ram[at.MODE_TIMER] * 2 - FINALE_FRAMES) / FINALE_FRAMES if fading else 1.0)
    draw_crown(ram, clock)
    pyxel.dither(1.0)


def draw_world(ram: bytes) -> None:
    wave, clock, wind = current_wave(ram), word(ram, at.WAVE_CLOCK), signed_byte(ram, at.WIND)
    fog = wave.piece.fog
    pyxel.camera((ram[at.FRAME] % 2 * 2 - 1) * SHAKE_STEP if ram[at.SHAKE] else 0, 0)
    draw_backdrop(wave.coast, clock, wind)
    draw_storm(ram, clock)
    draw_lane(ram, 0, clock, fog)
    draw_floes(ram, clock)
    draw_lane(ram, 1, clock, fog)
    if fog:
        draw_fog(clock)
    draw_light(aim(ram), ram[at.FOCUS], ram[at.FLASH], clock)
    draw_hail(ram, beam_of(ram), fog, clock)
    draw_shore(wave.coast, ram[at.LIGHT_MASK], ram[at.VILLAGE_FLASH], ram[at.MODE] != LOST)
    draw_weather(wave.coast, aim(ram), ram[at.FOCUS], clock, wind)
    draw_particles(ram)
    draw_popups(ram)
    pyxel.camera()
    draw_hud(ram)
    draw_banner(ram)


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
