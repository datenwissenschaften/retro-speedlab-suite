from collections.abc import Callable

from retrospeedlab.games.fusehop import story
from retrospeedlab.games.fusehop.codes import (
    CAVE_IN,
    CLEAR,
    COLLAPSE,
    CONFETTI,
    FINALE,
    INTRO,
    LOST,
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
from retrospeedlab.games.fusehop.effects import burst, shake, signal, tick_effects
from retrospeedlab.games.fusehop.layout import (
    CAPACITY,
    CHAMBER,
    CLEARED,
    CRATES_BLOWN,
    DROP_RNG,
    ENDLESS,
    FALLS,
    FOES_BLOWN,
    FRAME,
    FUSE,
    FX_RNG,
    HOPS,
    LIVES,
    MINE,
    MINE_SPLITS,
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
from retrospeedlab.games.fusehop.mines import MINES
from retrospeedlab.games.fusehop.play import update_play
from retrospeedlab.games.fusehop.stage import in_endless
from retrospeedlab.games.fusehop.transitions import begin_chamber, begin_mine, cue, next_chamber, switch
from retrospeedlab.games.fusehop.tuning import (
    CENTER,
    COLLAPSE_FRAMES,
    FIRST_CAPACITY,
    FIRST_FUSE,
    FIRST_LIVES,
    OVER_HOLD_FRAMES,
    TIMER_LIMIT,
    WIN_HOLD_FRAMES,
)
from retrospeedlab.games.shared.cutscene import Cutscene, next_shot
from retrospeedlab.games.shared.endless import ENDLESS_BUTTON, level_seed
from retrospeedlab.games.shared.pad import BEGIN, START
from retrospeedlab.games.shared.ram import set_triple, set_word, triple, word

FX_SEED = 0x5E21
DROP_SEED = 0x2B97
WORD_MASK = 0xFFFF
TITLE_CUE = 1
FIREWORK_EVERY = 14
FIREWORK_STEP = 61
FIREWORK_SPAN = 180
FIREWORK_RISE = 23
FIREWORK_TOP, FIREWORK_HEIGHT = 40, 70
COUNTERS = (CRATES_BLOWN, HOPS, FOES_BLOWN)


def new_run(ram: bytearray) -> None:
    ram[MINE], ram[CHAMBER], ram[LIVES], ram[FALLS] = 0, 0, FIRST_LIVES, 0
    ram[CAPACITY], ram[FUSE] = FIRST_CAPACITY, FIRST_FUSE
    set_word(ram, DROP_RNG, DROP_SEED)
    for counter in COUNTERS:
        set_word(ram, counter, 0)
    set_triple(ram, TIMER, 0)
    ram[MINE_SPLITS : MINE_SPLITS + len(MINES) * SPLIT_SIZE] = bytes(len(MINES) * SPLIT_SIZE)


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
        begin_mine(ram)


def telling(ram: bytearray, held: int, pressed: int) -> None:
    if pressed & BEGIN or next_shot(ram, MODE_TIMER, SHOT, story.INTRO):
        begin_mine(ram)


def intro(ram: bytearray, held: int, pressed: int) -> None:
    if not ram[MODE_TIMER]:
        switch(ram, PLAY, 0)


def lost(ram: bytearray, held: int, pressed: int) -> None:
    if ram[MODE_TIMER]:
        return
    if ram[LIVES]:
        begin_chamber(ram)
    elif in_endless(ram):
        cue(ram, OVER, OVER_HOLD_FRAMES)
    else:
        shake(ram, COLLAPSE_FRAMES // 4)
        signal(ram, CAVE_IN)
        switch(ram, COLLAPSE, COLLAPSE_FRAMES)


def collapsed(ram: bytearray, held: int, pressed: int) -> None:
    if ram[MODE_TIMER]:
        return
    ram[CHAMBER], ram[LIVES] = 0, FIRST_LIVES
    begin_mine(ram)


def cleared_chamber(ram: bytearray, held: int, pressed: int) -> None:
    if not ram[MODE_TIMER]:
        next_chamber(ram)


def finale(ram: bytearray, held: int, pressed: int) -> None:
    if ram[MODE_TIMER] % FIREWORK_EVERY == 0:
        step = ram[MODE_TIMER] // FIREWORK_EVERY
        spot = (
            CENTER - FIREWORK_SPAN // 2 + step * FIREWORK_STEP % FIREWORK_SPAN,
            FIREWORK_TOP + step * FIREWORK_RISE % FIREWORK_HEIGHT,
        )
        burst(ram, spot, CONFETTI, 10, 3)
        burst(ram, spot, SPARK, 4, 2)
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
    COLLAPSE: collapsed,
    CLEAR: cleared_chamber,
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
