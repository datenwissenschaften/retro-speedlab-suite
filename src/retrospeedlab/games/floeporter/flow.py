from collections.abc import Callable

from retrospeedlab.games.floeporter.codes import (
    CLEAR,
    CONFETTI,
    FINALE,
    INTRO,
    MELT,
    MUSIC,
    OVER,
    PLAY,
    SPARKLE,
    TIMED,
    TITLE,
    WIN,
    WORLD,
)
from retrospeedlab.games.floeporter.effects import burst, signal, tick_effects
from retrospeedlab.games.floeporter.floes import FLOES
from retrospeedlab.games.floeporter.layout import (
    CLEARED,
    ENDLESS,
    FLOE,
    FLOE_SPLITS,
    FRAME,
    FX_RNG,
    MODE,
    MODE_TIMER,
    PARS_MET,
    ROOM,
    RUN_SEED,
    SOUND_EVENTS,
    SPLIT_SIZE,
    TIMER,
    TITLE_CLOCK,
    TOTAL_MOVES,
    UNDOS,
    UNLOCKED,
)
from retrospeedlab.games.floeporter.play import update_play
from retrospeedlab.games.floeporter.transitions import begin_floe, cue, next_room, switch
from retrospeedlab.games.floeporter.tuning import CENTER, FIELD_TOP, OVER_HOLD_FRAMES, TIMER_LIMIT, WIN_HOLD_FRAMES
from retrospeedlab.games.shared.endless import ENDLESS_BUTTON, level_seed
from retrospeedlab.games.shared.pad import START
from retrospeedlab.games.shared.ram import set_triple, set_word, triple, word

FX_SEED = 0x1CE5
WORD_MASK = 0xFFFF
TITLE_CUE = 1
FIREWORK_EVERY = 12
FIREWORK_STEP = 53
FIREWORK_SPAN = 160
FIREWORK_RISE = 29
FIREWORK_HEIGHT = 90
COUNTERS = (TOTAL_MOVES, UNDOS)


def new_game(ram: bytearray) -> None:
    ram[FLOE], ram[ROOM], ram[PARS_MET] = 0, 0, 0
    for counter in COUNTERS:
        set_word(ram, counter, 0)
    set_triple(ram, TIMER, 0)
    ram[FLOE_SPLITS : FLOE_SPLITS + len(FLOES) * SPLIT_SIZE] = bytes(len(FLOES) * SPLIT_SIZE)
    begin_floe(ram)


def open_endless(ram: bytearray) -> None:
    ram[ENDLESS] = 1
    set_word(ram, RUN_SEED, level_seed(word(ram, TITLE_CLOCK), ram[FRAME]))
    set_word(ram, CLEARED, 0)


def title(ram: bytearray, held: int, pressed: int) -> None:
    set_word(ram, TITLE_CLOCK, (word(ram, TITLE_CLOCK) + 1) & WORD_MASK)
    if word(ram, TITLE_CLOCK) == TITLE_CUE:
        signal(ram, MUSIC)
    if pressed & START:
        new_game(ram)
    elif ram[UNLOCKED] and pressed & ENDLESS_BUTTON:
        open_endless(ram)
        new_game(ram)


def intro(ram: bytearray, held: int, pressed: int) -> None:
    if not ram[MODE_TIMER]:
        switch(ram, PLAY, 0)


def clear(ram: bytearray, held: int, pressed: int) -> None:
    if not ram[MODE_TIMER]:
        next_room(ram)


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
        switch(ram, WIN, WIN_HOLD_FRAMES)


def finished(ram: bytearray, held: int, pressed: int) -> None:
    if pressed & START and not ram[MODE_TIMER]:
        ram[UNLOCKED] = 1
        cue(ram, TITLE, 0)


def melt(ram: bytearray, held: int, pressed: int) -> None:
    if not ram[MODE_TIMER]:
        cue(ram, OVER, OVER_HOLD_FRAMES)


def endless_over(ram: bytearray, held: int, pressed: int) -> None:
    if pressed & START and not ram[MODE_TIMER]:
        ram[ENDLESS] = 0
        cue(ram, TITLE, 0)


HANDLERS: dict[int, Callable[[bytearray, int, int], None]] = {
    TITLE: title,
    INTRO: intro,
    PLAY: update_play,
    CLEAR: clear,
    FINALE: finale,
    WIN: finished,
    MELT: melt,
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
