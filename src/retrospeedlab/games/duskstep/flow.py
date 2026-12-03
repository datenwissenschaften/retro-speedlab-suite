from collections.abc import Callable

from retrospeedlab.games.duskstep.campaign import CAMPAIGN
from retrospeedlab.games.duskstep.codes import (
    CLEAR,
    CONFETTI,
    DROP,
    DROPPED,
    FEATHER,
    FINALE,
    INTRO,
    LOST,
    MUSIC,
    OVER,
    PLAY,
    STAR,
    TIMED,
    TITLE,
    WIN,
    WORLD,
)
from retrospeedlab.games.duskstep.effects import burst, shake, signal, tick_effects
from retrospeedlab.games.duskstep.fox import camera
from retrospeedlab.games.duskstep.layout import (
    BEST_COMBO,
    CLEARED,
    ENDLESS,
    FRAME,
    FX_RNG,
    JUMPS,
    LIVES,
    MODE,
    MODE_TIMER,
    ROUTE,
    ROUTE_SPLITS,
    RUN_SEED,
    SOUND_EVENTS,
    SPLIT_SIZE,
    STUMBLES,
    SWAPS,
    TIMER,
    TITLE_CLOCK,
    UNLOCKED,
)
from retrospeedlab.games.duskstep.play import update_play
from retrospeedlab.games.duskstep.stage import in_endless
from retrospeedlab.games.duskstep.transitions import begin_route, cue, next_route, respawn, restart_route, switch
from retrospeedlab.games.duskstep.tuning import (
    CENTER,
    DROP_FRAMES,
    FIRST_LIVES,
    OVER_HOLD_FRAMES,
    SHAKE_FRAMES,
    TIMER_LIMIT,
    WIN_HOLD_FRAMES,
)
from retrospeedlab.games.shared.endless import ENDLESS_BUTTON, level_seed
from retrospeedlab.games.shared.pad import START
from retrospeedlab.games.shared.ram import set_triple, set_word, triple, word

FX_SEED = 0x2D57
WORD_MASK = 0xFFFF
TITLE_CUE = 1
FIREWORK_EVERY = 12
FIREWORK_STEP = 59
FIREWORK_SPAN = 180
FIREWORK_RISE = 31
FIREWORK_HEIGHT = 80
FIREWORK_TOP = 30
COUNTERS = (JUMPS, SWAPS, STUMBLES)


def new_game(ram: bytearray) -> None:
    ram[ROUTE], ram[LIVES], ram[BEST_COMBO] = 0, FIRST_LIVES, 0
    for counter in COUNTERS:
        set_word(ram, counter, 0)
    set_triple(ram, TIMER, 0)
    ram[ROUTE_SPLITS : ROUTE_SPLITS + len(CAMPAIGN) * SPLIT_SIZE] = bytes(len(CAMPAIGN) * SPLIT_SIZE)
    begin_route(ram)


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


def lost(ram: bytearray, held: int, pressed: int) -> None:
    if ram[MODE_TIMER]:
        return
    if ram[LIVES]:
        respawn(ram)
    elif in_endless(ram):
        cue(ram, OVER, OVER_HOLD_FRAMES)
    else:
        shake(ram, SHAKE_FRAMES)
        signal(ram, DROPPED)
        switch(ram, DROP, DROP_FRAMES)


def dropped(ram: bytearray, held: int, pressed: int) -> None:
    if ram[MODE_TIMER]:
        return
    ram[LIVES] = FIRST_LIVES
    restart_route(ram)


def cleared_route(ram: bytearray, held: int, pressed: int) -> None:
    if not ram[MODE_TIMER]:
        next_route(ram)


def finale(ram: bytearray, held: int, pressed: int) -> None:
    if ram[MODE_TIMER] % FIREWORK_EVERY == 0:
        step = ram[MODE_TIMER] // FIREWORK_EVERY
        spot = (
            CENTER - FIREWORK_SPAN // 2 + step * FIREWORK_STEP % FIREWORK_SPAN,
            FIREWORK_TOP + step * FIREWORK_RISE % FIREWORK_HEIGHT,
        )
        burst(ram, spot, CONFETTI, 10, 3)
        burst(ram, spot, STAR if step % 2 else FEATHER, 4, 2)
    if not ram[MODE_TIMER]:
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
    INTRO: intro,
    PLAY: update_play,
    LOST: lost,
    DROP: dropped,
    CLEAR: cleared_route,
    FINALE: finale,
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
    before = camera(ram)
    HANDLERS[mode](ram, held, pressed)
    if mode in WORLD:
        tick_effects(ram, camera(ram) - before)
