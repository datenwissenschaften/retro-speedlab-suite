from collections.abc import Callable

from retrospeedlab.games.comet_courier import story
from retrospeedlab.games.comet_courier.codes import (
    CLEAR,
    DEFEATED,
    DYING,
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
from retrospeedlab.games.comet_courier.effects import signal, tick_effects
from retrospeedlab.games.comet_courier.layout import (
    BEST_COMBO,
    ENDLESS,
    ENDLESS_CLEARED,
    ENDLESS_SEED,
    FRAME,
    GEM_COUNT,
    LEVEL,
    LIVES,
    MODE,
    MODE_TIMER,
    RNG,
    SCORE,
    SHOT,
    SOUND_EVENTS,
    SPLIT,
    TIMER,
    UNLOCKED,
)
from retrospeedlab.games.comet_courier.layout import CHECKPOINT as CHECKPOINT_REACHED
from retrospeedlab.games.comet_courier.stages import BOSS_LEVEL
from retrospeedlab.games.comet_courier.tuning import GAME_OVER_FRAMES, INTRO_FRAMES, START_LIVES, WIN_RETURN_FRAMES
from retrospeedlab.games.comet_courier.world import begin_stage, coast, enter_stage, stage_of, update_world
from retrospeedlab.games.shared.cutscene import Cutscene, next_shot
from retrospeedlab.games.shared.endless import ENDLESS_BUTTON
from retrospeedlab.games.shared.lcg import next_random
from retrospeedlab.games.shared.pad import BEGIN, START
from retrospeedlab.games.shared.ram import set_triple, set_word, triple, word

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
    ram[LIVES], ram[LEVEL], ram[GEM_COUNT], ram[BEST_COMBO] = START_LIVES, 0, 0, 0
    set_triple(ram, SCORE, 0)
    set_triple(ram, TIMER, 0)


def new_game(ram: bytearray) -> None:
    new_run(ram)
    switch(ram, INTRO, INTRO_FRAMES)


def title(ram: bytearray, held: int, pressed: int) -> None:
    if ram[MODE_TIMER] == TITLE_CUE:
        signal(ram, MUSIC)
    if pressed & BEGIN:
        new_run(ram)
        roll(ram, STORY, story.INTRO)
    elif pressed & ENDLESS_BUTTON and ram[UNLOCKED]:
        ram[ENDLESS] = 1
        set_word(ram, ENDLESS_SEED, word(ram, RNG))
        new_game(ram)


def telling(ram: bytearray, held: int, pressed: int) -> None:
    if pressed & BEGIN or next_shot(ram, MODE_TIMER, SHOT, story.INTRO):
        switch(ram, INTRO, INTRO_FRAMES)


def intro(ram: bytearray, held: int, pressed: int) -> None:
    if ram[MODE_TIMER]:
        return
    set_triple(ram, SPLIT, 0)
    begin_stage(ram, stage_of(ram))
    switch(ram, PLAY, 0)


def play(ram: bytearray, held: int, pressed: int) -> None:
    update_world(ram, stage_of(ram), held, pressed, ram[FRAME])
    set_triple(ram, SPLIT, min(TIMER_LIMIT, triple(ram, SPLIT) + 1))


def dying(ram: bytearray, held: int, pressed: int) -> None:
    if ram[MODE_TIMER]:
        return
    if not ram[LIVES]:
        switch(ram, GAME_OVER, GAME_OVER_FRAMES)
        return
    ram[LIVES] -= 1
    enter_stage(ram, stage_of(ram), bool(ram[CHECKPOINT_REACHED]))
    switch(ram, PLAY, 0)


def clear(ram: bytearray, held: int, pressed: int) -> None:
    coast(ram, stage_of(ram))
    if ram[MODE_TIMER]:
        return
    if ram[ENDLESS]:
        set_word(ram, ENDLESS_CLEARED, min(CLEARED_LIMIT, word(ram, ENDLESS_CLEARED) + 1))
    else:
        ram[LEVEL] = min(BOSS_LEVEL, ram[LEVEL] + 1)
    switch(ram, INTRO, INTRO_FRAMES)


def defeated(ram: bytearray, held: int, pressed: int) -> None:
    if not ram[MODE_TIMER]:
        roll(ram, OUTRO, story.OUTRO)
        signal(ram, MUSIC)


def ending(ram: bytearray, held: int, pressed: int) -> None:
    if pressed & BEGIN or next_shot(ram, MODE_TIMER, SHOT, story.OUTRO):
        switch(ram, WIN, WIN_RETURN_FRAMES)


def finished(ram: bytearray, held: int, pressed: int) -> None:
    if not ram[MODE_TIMER] and pressed & START:
        power_on(ram, True)


def game_over(ram: bytearray, held: int, pressed: int) -> None:
    if ram[MODE_TIMER]:
        return
    if not ram[ENDLESS]:
        switch(ram, TITLE, 0)
    elif pressed & START:
        power_on(ram, True)


HANDLERS: dict[int, Callable[[bytearray, int, int], None]] = {
    TITLE: title,
    STORY: telling,
    INTRO: intro,
    PLAY: play,
    DYING: dying,
    CLEAR: clear,
    DEFEATED: defeated,
    OUTRO: ending,
    WIN: finished,
    GAME_OVER: game_over,
}


def power_on(ram: bytearray, unlocked: bool) -> None:
    ram[:] = bytes(len(ram))
    set_word(ram, RNG, TITLE_SEED)
    ram[UNLOCKED] = unlocked
    switch(ram, TITLE, TITLE_CUE + 1)


def advance(ram: bytearray, held: int, pressed: int) -> None:
    set_word(ram, SOUND_EVENTS, 0)
    ram[FRAME] = (ram[FRAME] + 1) & 0xFF
    next_random(ram, RNG)
    mode = ram[MODE]
    ram[MODE_TIMER] = max(0, ram[MODE_TIMER] - 1)
    if mode in TIMED:
        set_triple(ram, TIMER, min(TIMER_LIMIT, triple(ram, TIMER) + 1))
    if mode in WORLD:
        tick_effects(ram, ram[FRAME])
    HANDLERS[mode](ram, held, pressed)
