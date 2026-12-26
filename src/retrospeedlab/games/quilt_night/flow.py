from collections.abc import Callable

from retrospeedlab.games.quilt_night import story
from retrospeedlab.games.quilt_night.codes import (
    CLEAR,
    CONFETTI,
    FINALE,
    INTRO,
    LOST,
    MUSIC,
    OUTRO,
    OVER,
    PLAY,
    STAR,
    STORY,
    TIMED,
    TITLE,
    UNRAVEL,
    WIN,
    WORLD,
)
from retrospeedlab.games.quilt_night.effects import burst, shake, signal, tick_effects
from retrospeedlab.games.quilt_night.layout import (
    CATCHES,
    CLEARED,
    ENDLESS,
    FRAME,
    FX_RNG,
    LEVEL,
    LIVES,
    MISHAPS,
    MODE,
    MODE_TIMER,
    QUILT_SPLITS,
    RNG,
    RUN_SEED,
    SHOT,
    SOUND_EVENTS,
    SPLIT_SIZE,
    STITCHES,
    TIMER,
    TITLE_CLOCK,
    UNLOCKED,
)
from retrospeedlab.games.quilt_night.play import update_play
from retrospeedlab.games.quilt_night.quilts import CAMPAIGN
from retrospeedlab.games.quilt_night.stage import in_endless
from retrospeedlab.games.quilt_night.transitions import begin_quilt, cue, next_quilt, respawn, restart_quilt, switch
from retrospeedlab.games.quilt_night.tuning import (
    BYTE_LIMIT,
    CENTER,
    FIELD_HEIGHT,
    FIRST_LIVES,
    OVER_HOLD_FRAMES,
    SHAKE_FRAMES,
    TIMER_LIMIT,
    UNRAVEL_FRAMES,
    WIN_HOLD_FRAMES,
)
from retrospeedlab.games.shared.cutscene import Cutscene, next_shot
from retrospeedlab.games.shared.endless import ENDLESS_BUTTON, level_seed
from retrospeedlab.games.shared.pad import BEGIN, START
from retrospeedlab.games.shared.ram import set_triple, set_word, triple, word

FX_SEED = 0x51C7
CAMPAIGN_SEED = 0x0B0D
WORD_MASK = 0xFFFF
TITLE_CUE = 1
FIREWORK_EVERY = 12
FIREWORK_STEP = 61
FIREWORK_SPAN = 200
FIREWORK_RISE = 37
FIREWORK_TOP = 12
COUNTERS = (STITCHES, CATCHES, MISHAPS)
SPLIT_BYTES = len(CAMPAIGN) * SPLIT_SIZE


def new_run(ram: bytearray) -> None:
    ram[LEVEL], ram[LIVES] = 0, FIRST_LIVES
    for counter in COUNTERS:
        set_word(ram, counter, 0)
    set_triple(ram, TIMER, 0)
    ram[QUILT_SPLITS : QUILT_SPLITS + SPLIT_BYTES] = bytes(SPLIT_BYTES)
    set_word(ram, RNG, word(ram, RUN_SEED) if in_endless(ram) else CAMPAIGN_SEED)


def new_game(ram: bytearray) -> None:
    new_run(ram)
    begin_quilt(ram)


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
        begin_quilt(ram)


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
        cue(ram, UNRAVEL, UNRAVEL_FRAMES)


def unravel(ram: bytearray, held: int, pressed: int) -> None:
    if not ram[MODE_TIMER]:
        restart_quilt(ram)


def cleared_quilt(ram: bytearray, held: int, pressed: int) -> None:
    if not ram[MODE_TIMER]:
        next_quilt(ram)


def finale(ram: bytearray, held: int, pressed: int) -> None:
    if ram[MODE_TIMER] % FIREWORK_EVERY == 0:
        step = ram[MODE_TIMER] // FIREWORK_EVERY
        spot = (
            CENTER - FIREWORK_SPAN // 2 + step * FIREWORK_STEP % FIREWORK_SPAN,
            FIREWORK_TOP + step * FIREWORK_RISE % (FIELD_HEIGHT // 2),
        )
        burst(ram, spot, CONFETTI, 10, 3)
        burst(ram, spot, STAR, 4, 2)
    if not ram[MODE_TIMER]:
        roll(ram, OUTRO, story.OUTRO)
        signal(ram, MUSIC)


def ending(ram: bytearray, held: int, pressed: int) -> None:
    if pressed & BEGIN or next_shot(ram, MODE_TIMER, SHOT, story.OUTRO):
        cue(ram, WIN, WIN_HOLD_FRAMES)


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
    UNRAVEL: unravel,
    CLEAR: cleared_quilt,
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
    ram[FRAME] = (ram[FRAME] + 1) & BYTE_LIMIT
    mode = ram[MODE]
    ram[MODE_TIMER] = max(0, ram[MODE_TIMER] - 1)
    if mode in TIMED:
        set_triple(ram, TIMER, min(TIMER_LIMIT, triple(ram, TIMER) + 1))
    HANDLERS[mode](ram, held, pressed)
    if mode in WORLD:
        tick_effects(ram)
