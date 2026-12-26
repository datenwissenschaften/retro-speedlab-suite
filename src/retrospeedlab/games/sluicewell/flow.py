from collections.abc import Callable

from retrospeedlab.games.shared.cutscene import Cutscene, next_shot
from retrospeedlab.games.shared.endless import ENDLESS_BUTTON
from retrospeedlab.games.shared.pad import BEGIN, START
from retrospeedlab.games.shared.ram import set_triple, set_word, triple, word
from retrospeedlab.games.sluicewell import story
from retrospeedlab.games.sluicewell.codes import (
    CLEAR,
    CONFETTI,
    FINALE,
    INTRO,
    JAM,
    MUSIC,
    OUTRO,
    OVER,
    PLAY,
    SPARK,
    STORY,
    TIMED,
    TITLE,
    WIN,
    WORLD,
)
from retrospeedlab.games.sluicewell.effects import burst, signal, tick_effects
from retrospeedlab.games.sluicewell.endless_flow import close_endless, open_endless
from retrospeedlab.games.sluicewell.layout import (
    FRAME,
    FX_RNG,
    JAMS,
    LOCK,
    LOCK_SPLITS,
    MODE,
    MODE_TIMER,
    SHOT,
    SLUICES,
    SOUND_EVENTS,
    SPLIT_SIZE,
    TIMER,
    TITLE_CLOCK,
    TOTAL_ROWS,
    TOTAL_STONES,
    UNLOCKED,
)
from retrospeedlab.games.sluicewell.locks import LOCKS
from retrospeedlab.games.sluicewell.play import update_play
from retrospeedlab.games.sluicewell.spawn import begin_lock, spawn_stone
from retrospeedlab.games.sluicewell.stage import in_endless
from retrospeedlab.games.sluicewell.transitions import cue, jam, next_lock, switch
from retrospeedlab.games.sluicewell.tuning import (
    INTRO_FRAMES,
    OVER_HOLD_FRAMES,
    SCREEN_WIDTH,
    TIMER_LIMIT,
    WELL_TOP,
    WIN_HOLD_FRAMES,
)

FX_SEED = 0x5E11
FIREWORK_EVERY = 10
FIREWORK_STEP = 61
FIREWORK_MARGIN = 24
FIREWORK_HEIGHT = 96
FIREWORK_RISE = 37
WORD_MASK = 0xFFFF
TITLE_CUE = 1
COUNTERS = (TOTAL_ROWS, TOTAL_STONES, SLUICES)


# No music cue here, so the title theme plays on under the intro.
def roll(ram: bytearray, mode: int, cutscene: Cutscene) -> None:
    ram[MODE], ram[MODE_TIMER], ram[SHOT] = mode, cutscene.shots[0].frames, 0


def new_run(ram: bytearray) -> None:
    ram[LOCK], ram[JAMS] = 0, 0
    for counter in COUNTERS:
        set_word(ram, counter, 0)
    set_triple(ram, TIMER, 0)
    ram[LOCK_SPLITS : LOCK_SPLITS + len(LOCKS) * SPLIT_SIZE] = bytes(len(LOCKS) * SPLIT_SIZE)


def begin_intro(ram: bytearray) -> None:
    begin_lock(ram)
    cue(ram, INTRO, INTRO_FRAMES)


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
        begin_intro(ram)


def telling(ram: bytearray, held: int, pressed: int) -> None:
    if pressed & BEGIN or next_shot(ram, MODE_TIMER, SHOT, story.INTRO):
        begin_intro(ram)


def intro(ram: bytearray, held: int, pressed: int) -> None:
    if ram[MODE_TIMER]:
        return
    switch(ram, PLAY, 0)
    if not spawn_stone(ram):
        jam(ram)


def jammed(ram: bytearray, held: int, pressed: int) -> None:
    if ram[MODE_TIMER]:
        return
    if in_endless(ram):
        cue(ram, OVER, OVER_HOLD_FRAMES)
        return
    begin_intro(ram)


def clear(ram: bytearray, held: int, pressed: int) -> None:
    if not ram[MODE_TIMER]:
        next_lock(ram)
        begin_intro(ram)


def finale(ram: bytearray, held: int, pressed: int) -> None:
    if ram[MODE_TIMER] % FIREWORK_EVERY == 0:
        step = ram[MODE_TIMER] // FIREWORK_EVERY
        spot = (
            FIREWORK_MARGIN + step * FIREWORK_STEP % (SCREEN_WIDTH - 2 * FIREWORK_MARGIN),
            WELL_TOP + step * FIREWORK_RISE % FIREWORK_HEIGHT,
        )
        burst(ram, spot, CONFETTI, 10, 3)
        burst(ram, spot, SPARK, 4, 2)
    if not ram[MODE_TIMER]:
        roll(ram, OUTRO, story.OUTRO)


def ending(ram: bytearray, held: int, pressed: int) -> None:
    if pressed & BEGIN or next_shot(ram, MODE_TIMER, SHOT, story.OUTRO):
        cue(ram, WIN, WIN_HOLD_FRAMES)


def finished(ram: bytearray, held: int, pressed: int) -> None:
    if pressed & START and not ram[MODE_TIMER]:
        ram[UNLOCKED] = 1
        cue(ram, TITLE, 0)


def endless_over(ram: bytearray, held: int, pressed: int) -> None:
    if pressed & START and not ram[MODE_TIMER]:
        close_endless(ram)
        cue(ram, TITLE, 0)


HANDLERS: dict[int, Callable[[bytearray, int, int], None]] = {
    TITLE: title,
    STORY: telling,
    INTRO: intro,
    PLAY: update_play,
    JAM: jammed,
    CLEAR: clear,
    FINALE: finale,
    OUTRO: ending,
    WIN: finished,
    OVER: endless_over,
}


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
        tick_effects(ram)
    HANDLERS[mode](ram, held, pressed)
