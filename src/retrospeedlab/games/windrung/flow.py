from collections.abc import Callable

from retrospeedlab.games.shared.cutscene import Cutscene, next_shot
from retrospeedlab.games.shared.endless import ENDLESS_BUTTON, level_seed
from retrospeedlab.games.shared.pad import BEGIN, START
from retrospeedlab.games.shared.ram import set_triple, set_word, triple, word
from retrospeedlab.games.windrung import story
from retrospeedlab.games.windrung.codes import (
    CLEAR,
    COLLAPSE,
    CONFETTI,
    FINALE,
    GROUNDED,
    INTRO,
    LOST,
    MUSIC,
    OUTRO,
    OVER,
    PAPER,
    PLAY,
    STORY,
    TIMED,
    TITLE,
    WIN,
    WORLD,
)
from retrospeedlab.games.windrung.effects import burst, shake, signal, tick_effects
from retrospeedlab.games.windrung.layout import (
    CLEARED,
    DELIVERY,
    ENDLESS,
    FRAME,
    FX_RNG,
    GUST_RNG,
    JET_FRAMES,
    LIVES,
    MODE,
    MODE_TIMER,
    POPS,
    RUN_SEED,
    SHOT,
    SKY,
    SKY_SPLITS,
    SOUND_EVENTS,
    SPLIT_SIZE,
    TIMER,
    TITLE_CLOCK,
    UNLOCKED,
)
from retrospeedlab.games.windrung.play import update_play
from retrospeedlab.games.windrung.skies import SKIES
from retrospeedlab.games.windrung.stage import in_endless
from retrospeedlab.games.windrung.transitions import begin_course, begin_sky, cue, next_course, switch
from retrospeedlab.games.windrung.tuning import (
    COLLAPSE_FRAMES,
    FIELD_HEIGHT,
    FIRST_LIVES,
    OVER_HOLD_FRAMES,
    TIMER_LIMIT,
    VIEW_WIDTH,
    WIN_HOLD_FRAMES,
)

FX_SEED = 0x3A71
GUST_SEED = 0x6C1D
WORD_MASK = 0xFFFF
TITLE_CUE = 1
FIREWORK_EVERY = 16
FIREWORK_STEP = 67
FIREWORK_RISE = 29
FIREWORK_TOP, FIREWORK_HEIGHT = 30, 90
FIREWORK_LEFT = 24


def new_run(ram: bytearray) -> None:
    ram[SKY], ram[DELIVERY], ram[LIVES], ram[POPS] = 0, 0, FIRST_LIVES, 0
    set_word(ram, GUST_RNG, GUST_SEED)
    set_word(ram, JET_FRAMES, 0)
    set_triple(ram, TIMER, 0)
    ram[SKY_SPLITS : SKY_SPLITS + len(SKIES) * SPLIT_SIZE] = bytes(len(SKIES) * SPLIT_SIZE)


def new_game(ram: bytearray) -> None:
    new_run(ram)
    begin_sky(ram)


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
        new_game(ram)


def telling(ram: bytearray, held: int, pressed: int) -> None:
    if pressed & BEGIN or next_shot(ram, MODE_TIMER, SHOT, story.INTRO):
        begin_sky(ram)


def intro(ram: bytearray, held: int, pressed: int) -> None:
    if not ram[MODE_TIMER]:
        switch(ram, PLAY, 0)


def lost(ram: bytearray, held: int, pressed: int) -> None:
    if ram[MODE_TIMER]:
        return
    if ram[LIVES]:
        begin_course(ram)
    elif in_endless(ram):
        cue(ram, OVER, OVER_HOLD_FRAMES)
    else:
        shake(ram, COLLAPSE_FRAMES // 4)
        signal(ram, GROUNDED)
        switch(ram, COLLAPSE, COLLAPSE_FRAMES)


def grounded(ram: bytearray, held: int, pressed: int) -> None:
    if ram[MODE_TIMER]:
        return
    ram[DELIVERY], ram[LIVES] = 0, FIRST_LIVES
    begin_sky(ram)


def cleared_course(ram: bytearray, held: int, pressed: int) -> None:
    if not ram[MODE_TIMER]:
        next_course(ram)


def finale(ram: bytearray, held: int, pressed: int) -> None:
    if ram[MODE_TIMER] % FIREWORK_EVERY == 0:
        step = ram[MODE_TIMER] // FIREWORK_EVERY
        spot = (
            FIREWORK_LEFT + step * FIREWORK_STEP % (VIEW_WIDTH - 2 * FIREWORK_LEFT),
            min(FIELD_HEIGHT - 1, FIREWORK_TOP + step * FIREWORK_RISE % FIREWORK_HEIGHT),
        )
        burst(ram, spot, CONFETTI, 10, 3)
        burst(ram, spot, PAPER, 4, 2)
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
    COLLAPSE: grounded,
    CLEAR: cleared_course,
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
