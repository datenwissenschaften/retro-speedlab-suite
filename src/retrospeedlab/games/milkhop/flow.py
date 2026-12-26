from collections.abc import Callable

from retrospeedlab.games.milkhop import story
from retrospeedlab.games.milkhop.codes import (
    BELL,
    CLEAR,
    CONFETTI,
    FINALE,
    INTRO,
    LOST,
    MUSIC,
    OUTRO,
    OVER,
    PLAY,
    SPARKLE,
    SPILL,
    SPILLED,
    STORY,
    TIMED,
    TITLE,
    WIN,
    WORLD,
)
from retrospeedlab.games.milkhop.districts import CAMPAIGN
from retrospeedlab.games.milkhop.effects import burst, shake, signal, tick_effects
from retrospeedlab.games.milkhop.layout import (
    CLEARED,
    CLOCK,
    DISTRICT,
    DISTRICT_SPLITS,
    ENDLESS,
    FRAME,
    FX_RNG,
    HOPS,
    LIVES,
    LONG_HOPS,
    MISHAPS,
    MODE,
    MODE_TIMER,
    RUN_SEED,
    SHOT,
    SOUND_EVENTS,
    SPLIT_SIZE,
    TIMER,
    TITLE_CLOCK,
    UNLOCKED,
)
from retrospeedlab.games.milkhop.play import update_play
from retrospeedlab.games.milkhop.stage import current_district, in_endless
from retrospeedlab.games.milkhop.traffic import advance_traffic, bell_starts
from retrospeedlab.games.milkhop.transitions import begin_district, cue, next_street, respawn, restart_district, switch
from retrospeedlab.games.milkhop.tuning import (
    CENTER,
    FIELD_TOP,
    FIRST_LIVES,
    OVER_HOLD_FRAMES,
    SHAKE_FRAMES,
    SPILL_FRAMES,
    TIMER_LIMIT,
    WIN_HOLD_FRAMES,
)
from retrospeedlab.games.shared.cutscene import Cutscene, next_shot
from retrospeedlab.games.shared.endless import ENDLESS_BUTTON, level_seed
from retrospeedlab.games.shared.pad import BEGIN, START
from retrospeedlab.games.shared.ram import set_triple, set_word, triple, word

FX_SEED = 0x6A11
WORD_MASK = 0xFFFF
TITLE_CUE = 1
FIREWORK_EVERY = 12
FIREWORK_STEP = 59
FIREWORK_SPAN = 180
FIREWORK_RISE = 31
FIREWORK_HEIGHT = 80
COUNTERS = (HOPS, LONG_HOPS, MISHAPS)


def new_run(ram: bytearray) -> None:
    ram[DISTRICT], ram[LIVES] = 0, FIRST_LIVES
    for counter in COUNTERS:
        set_word(ram, counter, 0)
    set_triple(ram, TIMER, 0)
    ram[DISTRICT_SPLITS : DISTRICT_SPLITS + len(CAMPAIGN) * SPLIT_SIZE] = bytes(len(CAMPAIGN) * SPLIT_SIZE)


# No music cue here, so the title theme plays on under the intro.
def roll(ram: bytearray, mode: int, cutscene: Cutscene) -> None:
    ram[MODE], ram[MODE_TIMER], ram[SHOT] = mode, cutscene.shots[0].frames, 0


def open_endless(ram: bytearray) -> None:
    ram[ENDLESS] = 1
    set_word(ram, RUN_SEED, level_seed(word(ram, TITLE_CLOCK), ram[FRAME]))
    set_word(ram, CLEARED, 0)


def title(ram: bytearray, held: int, pressed: int) -> None:
    set_word(ram, TITLE_CLOCK, (word(ram, TITLE_CLOCK) + 1) & WORD_MASK)
    if word(ram, TITLE_CLOCK) == TITLE_CUE:
        signal(ram, MUSIC)
    if pressed & BEGIN:
        new_run(ram)
        roll(ram, STORY, story.INTRO)
    elif ram[UNLOCKED] and pressed & ENDLESS_BUTTON:
        open_endless(ram)
        new_run(ram)
        begin_district(ram)


def telling(ram: bytearray, held: int, pressed: int) -> None:
    if pressed & BEGIN or next_shot(ram, MODE_TIMER, SHOT, story.INTRO):
        begin_district(ram)


def intro(ram: bytearray, held: int, pressed: int) -> None:
    if not ram[MODE_TIMER]:
        switch(ram, PLAY, 0)


def lost(ram: bytearray, held: int, pressed: int) -> None:
    if ram[MODE_TIMER]:
        return
    if ram[LIVES]:
        respawn(ram)
    elif in_endless(ram):
        cue(ram, OVER, OVER_HOLD_FRAMES)
    else:
        shake(ram, SHAKE_FRAMES)
        signal(ram, SPILLED)
        switch(ram, SPILL, SPILL_FRAMES)


def spilled(ram: bytearray, held: int, pressed: int) -> None:
    if ram[MODE_TIMER]:
        return
    ram[LIVES] = FIRST_LIVES
    restart_district(ram)


def cleared_street(ram: bytearray, held: int, pressed: int) -> None:
    if not ram[MODE_TIMER]:
        next_street(ram)


def finale(ram: bytearray, held: int, pressed: int) -> None:
    if ram[MODE_TIMER] % FIREWORK_EVERY == 0:
        step = ram[MODE_TIMER] // FIREWORK_EVERY
        spot = (
            CENTER - FIREWORK_SPAN // 2 + step * FIREWORK_STEP % FIREWORK_SPAN,
            FIELD_TOP + 10 + step * FIREWORK_RISE % FIREWORK_HEIGHT,
        )
        burst(ram, spot, CONFETTI, 10, 3)
        burst(ram, spot, SPARKLE, 4, 2)
    if not ram[MODE_TIMER]:
        roll(ram, OUTRO, story.OUTRO)
        signal(ram, MUSIC)


def ending(ram: bytearray, held: int, pressed: int) -> None:
    if pressed & BEGIN or next_shot(ram, MODE_TIMER, SHOT, story.OUTRO):
        switch(ram, WIN, WIN_HOLD_FRAMES)


def finished(ram: bytearray, held: int, pressed: int) -> None:
    if pressed & START and not ram[MODE_TIMER]:
        ram[UNLOCKED] = 1
        cue(ram, TITLE, 0)


def endless_over(ram: bytearray, held: int, pressed: int) -> None:
    if pressed & START and not ram[MODE_TIMER]:
        ram[ENDLESS] = 0
        cue(ram, TITLE, 0)


HANDLERS: dict[int, Callable[[bytearray, int, int], None]] = {
    TITLE: title,
    STORY: telling,
    INTRO: intro,
    PLAY: update_play,
    LOST: lost,
    SPILL: spilled,
    CLEAR: cleared_street,
    FINALE: finale,
    OUTRO: ending,
    WIN: finished,
    OVER: endless_over,
}


def run_world(ram: bytearray) -> None:
    tick_effects(ram)
    district = current_district(ram)
    advance_traffic(ram, district)
    set_word(ram, CLOCK, (word(ram, CLOCK) + 1) & WORD_MASK)
    if ram[MODE] == PLAY and any(bell_starts(ram, lane) for lane in district.lanes):
        signal(ram, BELL)


def power_on(ram: bytearray, unlocked: bool) -> None:
    ram[:] = bytes(len(ram))
    ram[UNLOCKED] = int(unlocked)
    set_word(ram, FX_RNG, FX_SEED)
    switch(ram, TITLE, 0)


def advance(ram: bytearray, held: int, pressed: int) -> None:
    set_word(ram, SOUND_EVENTS, 0)
    ram[FRAME] = (ram[FRAME] + 1) & 0xFF
    mode = ram[MODE]
    ram[MODE_TIMER] = max(0, ram[MODE_TIMER] - 1)
    if mode in TIMED:
        set_triple(ram, TIMER, min(TIMER_LIMIT, triple(ram, TIMER) + 1))
    if mode in WORLD:
        run_world(ram)
    HANDLERS[mode](ram, held, pressed)
