from retrospeedlab.games.hailward.codes import INTRO
from retrospeedlab.games.hailward.crown import start_crown
from retrospeedlab.games.hailward.effects import cue
from retrospeedlab.games.hailward.floes import start_floes
from retrospeedlab.games.hailward.layout import (
    AIM,
    LAUNCH_TIMER,
    LIGHT_MASK,
    RNG,
    SLOTS_END,
    SLOTS_START,
    WAVE_STATE,
    WAVE_STATE_END,
)
from retrospeedlab.games.hailward.stage import current_wave
from retrospeedlab.games.hailward.storm import start_storm
from retrospeedlab.games.hailward.tuning import AIM_START, INTRO_FRAMES
from retrospeedlab.games.hailward.village import ALL_LIT
from retrospeedlab.games.shared.ram import set_word

WORD = 0xFFFF


def begin_wave(ram: bytearray) -> None:
    wave = current_wave(ram)
    ram[WAVE_STATE:WAVE_STATE_END] = bytes(WAVE_STATE_END - WAVE_STATE)
    ram[SLOTS_START:SLOTS_END] = bytes(SLOTS_END - SLOTS_START)
    set_word(ram, AIM, AIM_START & WORD)
    set_word(ram, RNG, wave.seed)
    ram[LIGHT_MASK], ram[LAUNCH_TIMER] = ALL_LIT, wave.fleet.first_launch
    start_storm(ram, wave)
    start_floes(ram, wave)
    if wave.piece.crown:
        start_crown(ram)
    cue(ram, INTRO, INTRO_FRAMES)
