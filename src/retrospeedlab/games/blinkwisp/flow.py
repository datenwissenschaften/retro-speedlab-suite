from collections.abc import Callable

from retrospeedlab.games.blinkwisp.areas import AREAS
from retrospeedlab.games.blinkwisp.boss import boss_center
from retrospeedlab.games.blinkwisp.codes import (
    CLEAR,
    DEFEAT,
    DYING,
    INTRO,
    MUSIC,
    OVER,
    PLAY,
    SCORCH,
    SHIFT,
    SPARK,
    TIMED,
    TITLE,
    WIN,
    WORLD,
)
from retrospeedlab.games.blinkwisp.effects import burst, shake, signal, tick_effects
from retrospeedlab.games.blinkwisp.endless_run import endless, next_level, open_endless, spend_life
from retrospeedlab.games.blinkwisp.grid import cell_center, room_in
from retrospeedlab.games.blinkwisp.layout import (
    AREA,
    AREA_SPLITS,
    BEST_CHAIN,
    CHAIN,
    DEATHS,
    ENDLESS,
    FRAME,
    HEALTH,
    MODE,
    MODE_TIMER,
    RNG,
    ROOMS_SEEN,
    SCORE,
    SOUND_EVENTS,
    SPLIT,
    SPLIT_SIZE,
    TIMER,
    UNLOCKED,
)
from retrospeedlab.games.blinkwisp.modes import cue, switch
from retrospeedlab.games.blinkwisp.rooms import enter_room, reenter
from retrospeedlab.games.blinkwisp.tuning import (
    INTRO_FRAMES,
    MAX_HEALTH,
    OVER_RETURN_FRAMES,
    TIMER_LIMIT,
    WIN_RETURN_FRAMES,
)
from retrospeedlab.games.blinkwisp.world import record_split, update_play
from retrospeedlab.games.shared.endless import ENDLESS_BUTTON
from retrospeedlab.games.shared.lcg import next_random
from retrospeedlab.games.shared.pad import BEGIN, START
from retrospeedlab.games.shared.ram import set_triple, set_word, triple

TITLE_SEED = 0xB11C
TITLE_CUE = 1
SPLIT_MODES = frozenset({PLAY, SHIFT, DYING, DEFEAT})
BLAST_EVERY = 10
BLAST_SHAKE = 6
BLAST_DRIFT = (-10, 6, 12, -4, 0, 9, -12, 3)


def new_game(ram: bytearray) -> None:
    ram[AREA], ram[DEATHS], ram[BEST_CHAIN], ram[CHAIN] = 0, 0, 0, 0
    set_triple(ram, SCORE, 0)
    set_triple(ram, TIMER, 0)
    ram[AREA_SPLITS : AREA_SPLITS + len(AREAS) * SPLIT_SIZE] = bytes(len(AREAS) * SPLIT_SIZE)
    cue(ram, INTRO, INTRO_FRAMES)


def begin_area(ram: bytearray) -> None:
    start = room_in(ram, 0).start
    if start is None:
        raise ValueError(f"Area {ram[AREA]} has no start in its first room")
    ram[ROOMS_SEEN], ram[HEALTH] = 0, MAX_HEALTH
    set_triple(ram, SPLIT, 0)
    enter_room(ram, 0, *cell_center(start))
    switch(ram, PLAY, 0)


def title(ram: bytearray, held: int, pressed: int) -> None:
    if ram[MODE_TIMER] == TITLE_CUE:
        signal(ram, MUSIC)
    if pressed & BEGIN:
        new_game(ram)
    elif pressed & ENDLESS_BUTTON and ram[UNLOCKED]:
        open_endless(ram)
        new_game(ram)


def intro(ram: bytearray, held: int, pressed: int) -> None:
    if not ram[MODE_TIMER]:
        begin_area(ram)


def shift(ram: bytearray, held: int, pressed: int) -> None:
    if not ram[MODE_TIMER]:
        switch(ram, PLAY, 0)


def dying(ram: bytearray, held: int, pressed: int) -> None:
    if ram[MODE_TIMER]:
        return
    if endless(ram) and spend_life(ram):
        cue(ram, OVER, OVER_RETURN_FRAMES)
        return
    ram[HEALTH] = MAX_HEALTH
    reenter(ram)
    switch(ram, PLAY, 0)


def clear(ram: bytearray, held: int, pressed: int) -> None:
    if ram[MODE_TIMER]:
        return
    if endless(ram):
        next_level(ram)
    else:
        ram[AREA] += 1
    cue(ram, INTRO, INTRO_FRAMES)


def defeat(ram: bytearray, held: int, pressed: int) -> None:
    if ram[MODE_TIMER] % BLAST_EVERY == 0:
        x, y = boss_center(ram)
        step = ram[MODE_TIMER] // BLAST_EVERY
        burst(ram, x + BLAST_DRIFT[step % len(BLAST_DRIFT)], y + BLAST_DRIFT[(step + 2) % len(BLAST_DRIFT)], SPARK, 6)
        shake(ram, BLAST_SHAKE)
        signal(ram, SCORCH)
    if not ram[MODE_TIMER]:
        record_split(ram)
        cue(ram, WIN, WIN_RETURN_FRAMES)


def finished(ram: bytearray, held: int, pressed: int) -> None:
    if not ram[MODE_TIMER] and pressed & START:
        ram[UNLOCKED] = 1
        cue(ram, TITLE, 0)


def over(ram: bytearray, held: int, pressed: int) -> None:
    if not ram[MODE_TIMER] and pressed & START:
        ram[ENDLESS] = 0
        cue(ram, TITLE, 0)


HANDLERS: dict[int, Callable[[bytearray, int, int], None]] = {
    TITLE: title,
    INTRO: intro,
    PLAY: update_play,
    SHIFT: shift,
    DYING: dying,
    CLEAR: clear,
    DEFEAT: defeat,
    WIN: finished,
    OVER: over,
}


def power_on(ram: bytearray) -> None:
    ram[:] = bytes(len(ram))
    set_word(ram, RNG, TITLE_SEED)
    switch(ram, TITLE, TITLE_CUE + 1)


def advance(ram: bytearray, held: int, pressed: int) -> None:
    set_word(ram, SOUND_EVENTS, 0)
    ram[FRAME] = (ram[FRAME] + 1) & 0xFF
    next_random(ram, RNG)
    mode = ram[MODE]
    ram[MODE_TIMER] = max(0, ram[MODE_TIMER] - 1)
    if mode in TIMED:
        set_triple(ram, TIMER, min(TIMER_LIMIT, triple(ram, TIMER) + 1))
    if mode in SPLIT_MODES:
        set_triple(ram, SPLIT, min(TIMER_LIMIT, triple(ram, SPLIT) + 1))
    if mode in WORLD:
        tick_effects(ram, ram[FRAME])
    HANDLERS[mode](ram, held, pressed)
