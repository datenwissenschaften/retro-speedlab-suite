from collections.abc import Callable

from retrospeedlab.games.shared.cutscene import Cutscene, next_shot
from retrospeedlab.games.shared.endless import ENDLESS_BUTTON
from retrospeedlab.games.shared.lcg import next_random
from retrospeedlab.games.shared.pad import BEGIN, START
from retrospeedlab.games.shared.ram import set_triple, set_word, triple, word
from retrospeedlab.games.sumspire import story
from retrospeedlab.games.sumspire.codes import (
    CLEAR,
    DEFEATED,
    DOOR,
    DYING,
    ENDLESS_OVER,
    GAME_OVER,
    INTRO,
    MUSIC,
    OUTRO,
    PLAY,
    STORY,
    TIMED,
    TITLE,
    WIN,
    WORLD,
)
from retrospeedlab.games.sumspire.effects import signal, tick_effects
from retrospeedlab.games.sumspire.floors import LAST_TOWER
from retrospeedlab.games.sumspire.layout import (
    BEST_CHAIN,
    CLOSE_CALLS,
    ENDLESS,
    ENDLESS_CLEARED,
    ENDLESS_END,
    ENDLESS_SEED,
    FLOOR,
    FRAME,
    LEVEL,
    LIVES,
    MODE,
    MODE_TIMER,
    RNG,
    SHOT,
    SOUND_EVENTS,
    SPLIT,
    SPLIT_SIZE,
    SPLITS,
    TIMER,
    TOTAL_EATEN,
    UNLOCKED,
)
from retrospeedlab.games.sumspire.tuning import (
    CLEAR_FRAMES,
    GAME_OVER_FRAMES,
    INTRO_FRAMES,
    START_LIVES,
    WIN_RETURN_FRAMES,
)
from retrospeedlab.games.sumspire.world import (
    begin_floor,
    begin_tower,
    coast,
    enter_floor,
    floor_of,
    tower_of,
    update_world,
)

TIMER_LIMIT = 0xFFFFFF
TITLE_SEED = 0x5EED
TITLE_CUE = 1
CLEARED_LIMIT = 0xFFFF


def switch(ram: bytearray, mode: int, frames: int) -> None:
    ram[MODE], ram[MODE_TIMER] = mode, frames
    signal(ram, MUSIC)


# No music cue here, so the title theme plays on under the intro.
def roll(ram: bytearray, mode: int, cutscene: Cutscene) -> None:
    ram[MODE], ram[MODE_TIMER], ram[SHOT] = mode, cutscene.shots[0].frames, 0


def new_run(ram: bytearray) -> None:
    ram[LIVES], ram[LEVEL], ram[FLOOR], ram[CLOSE_CALLS], ram[BEST_CHAIN] = START_LIVES, 0, 0, 0, 0
    set_word(ram, TOTAL_EATEN, 0)
    set_triple(ram, TIMER, 0)
    ram[SPLITS : SPLITS + (LAST_TOWER + 1) * SPLIT_SIZE] = bytes((LAST_TOWER + 1) * SPLIT_SIZE)


def new_game(ram: bytearray) -> None:
    new_run(ram)
    switch(ram, INTRO, INTRO_FRAMES)


def title(ram: bytearray, held: int, pressed: int) -> None:
    if ram[MODE_TIMER] == TITLE_CUE:
        signal(ram, MUSIC)
    if pressed & BEGIN:
        new_run(ram)
        roll(ram, STORY, story.INTRO)
    elif ram[UNLOCKED] and pressed & ENDLESS_BUTTON:
        start_endless(ram)


def start_endless(ram: bytearray) -> None:
    ram[ENDLESS] = 1
    set_word(ram, ENDLESS_SEED, word(ram, RNG))
    set_word(ram, ENDLESS_CLEARED, 0)
    new_game(ram)


def telling(ram: bytearray, held: int, pressed: int) -> None:
    if pressed & BEGIN or next_shot(ram, MODE_TIMER, SHOT, story.INTRO):
        switch(ram, INTRO, INTRO_FRAMES)


def intro(ram: bytearray, held: int, pressed: int) -> None:
    if ram[MODE_TIMER]:
        return
    set_triple(ram, SPLIT, 0)
    begin_tower(ram)
    switch(ram, PLAY, 0)


def play(ram: bytearray, held: int, pressed: int) -> None:
    update_world(ram, held, pressed)
    set_triple(ram, SPLIT, min(TIMER_LIMIT, triple(ram, SPLIT) + 1))


def door(ram: bytearray, held: int, pressed: int) -> None:
    if ram[MODE_TIMER]:
        return
    if ram[FLOOR] + 1 < len(tower_of(ram).floors):
        ram[FLOOR] += 1
        begin_floor(ram)
        ram[MODE] = PLAY
        if floor_of(ram).king is not None:
            signal(ram, MUSIC)
        return
    set_triple(ram, SPLITS + ram[LEVEL] * SPLIT_SIZE, triple(ram, SPLIT))
    switch(ram, CLEAR, CLEAR_FRAMES)


def dying(ram: bytearray, held: int, pressed: int) -> None:
    coast(ram)
    if ram[MODE_TIMER]:
        return
    if ram[LIVES]:
        ram[LIVES] -= 1
        enter_floor(ram)
        ram[MODE] = PLAY
    elif ram[ENDLESS]:
        switch(ram, ENDLESS_OVER, WIN_RETURN_FRAMES)
    else:
        switch(ram, GAME_OVER, GAME_OVER_FRAMES)


def clear(ram: bytearray, held: int, pressed: int) -> None:
    if ram[MODE_TIMER]:
        return
    if ram[ENDLESS]:
        set_word(ram, ENDLESS_CLEARED, min(CLEARED_LIMIT, word(ram, ENDLESS_CLEARED) + 1))
    else:
        ram[LEVEL] = min(LAST_TOWER, ram[LEVEL] + 1)
    switch(ram, INTRO, INTRO_FRAMES)


def defeated(ram: bytearray, held: int, pressed: int) -> None:
    if ram[MODE_TIMER]:
        return
    set_triple(ram, SPLITS + ram[LEVEL] * SPLIT_SIZE, triple(ram, SPLIT))
    roll(ram, OUTRO, story.OUTRO)
    signal(ram, MUSIC)


def ending(ram: bytearray, held: int, pressed: int) -> None:
    if pressed & BEGIN or next_shot(ram, MODE_TIMER, SHOT, story.OUTRO):
        switch(ram, WIN, WIN_RETURN_FRAMES)


def finished(ram: bytearray, held: int, pressed: int) -> None:
    if not ram[MODE_TIMER] and pressed & START:
        power_on(ram, True)


def game_over(ram: bytearray, held: int, pressed: int) -> None:
    if not ram[MODE_TIMER]:
        switch(ram, TITLE, 0)


def endless_over(ram: bytearray, held: int, pressed: int) -> None:
    if not ram[MODE_TIMER] and pressed & START:
        ram[ENDLESS:ENDLESS_END] = bytes(ENDLESS_END - ENDLESS)
        switch(ram, TITLE, 0)


HANDLERS: dict[int, Callable[[bytearray, int, int], None]] = {
    TITLE: title,
    STORY: telling,
    INTRO: intro,
    PLAY: play,
    DOOR: door,
    DYING: dying,
    CLEAR: clear,
    DEFEATED: defeated,
    OUTRO: ending,
    WIN: finished,
    GAME_OVER: game_over,
    ENDLESS_OVER: endless_over,
}


def power_on(ram: bytearray, unlocked: bool) -> None:
    ram[:] = bytes(len(ram))
    ram[UNLOCKED] = unlocked
    set_word(ram, RNG, TITLE_SEED)
    switch(ram, TITLE, TITLE_CUE + 1)


def advance(ram: bytearray, held: int, pressed: int) -> None:
    set_word(ram, SOUND_EVENTS, 0)
    ram[FRAME] = (ram[FRAME] + 1) & 0xFF
    next_random(ram, RNG)
    ram[MODE_TIMER] = max(0, ram[MODE_TIMER] - 1)
    mode = ram[MODE]
    if mode in TIMED:
        set_triple(ram, TIMER, min(TIMER_LIMIT, triple(ram, TIMER) + 1))
    if mode in WORLD:
        tick_effects(ram, ram[FRAME])
    HANDLERS[mode](ram, held, pressed)
