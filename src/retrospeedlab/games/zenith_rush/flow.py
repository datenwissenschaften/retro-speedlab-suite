from collections.abc import Callable

from retrospeedlab.games.shared.cutscene import Cutscene, next_shot
from retrospeedlab.games.shared.endless import ENDLESS_BUTTON
from retrospeedlab.games.shared.lcg import next_random
from retrospeedlab.games.shared.pad import BEGIN, START
from retrospeedlab.games.shared.ram import set_triple, set_word, triple, word
from retrospeedlab.games.zenith_rush import story
from retrospeedlab.games.zenith_rush.boss import boss_x, boss_y
from retrospeedlab.games.zenith_rush.codes import (
    BIG_BOOM,
    BOOM,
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
from retrospeedlab.games.zenith_rush.course import begin_endless, count_clear, endless_on, leave_endless
from retrospeedlab.games.zenith_rush.effects import shake, signal, spark, tick_effects
from retrospeedlab.games.zenith_rush.harm import ship_hit
from retrospeedlab.games.zenith_rush.layout import (
    BEST_CHAIN,
    FRAME,
    LEVEL,
    LIVES,
    MODE,
    MODE_TIMER,
    PARRIES,
    RNG,
    SCORE,
    SHOT,
    SOUND_EVENTS,
    SPLIT,
    SPLIT_SIZE,
    SPLITS,
    TIMER,
    UNLOCKED,
)
from retrospeedlab.games.zenith_rush.modes import switch
from retrospeedlab.games.zenith_rush.stages import FINAL_LEVEL, STAGES
from retrospeedlab.games.zenith_rush.tuning import GAME_OVER_FRAMES, INTRO_FRAMES, START_LIVES, WIN_RETURN_FRAMES
from retrospeedlab.games.zenith_rush.world import begin_stage, crash, respawn, update_world

TIMER_LIMIT = 0xFFFFFF
TITLE_SEED = 0x2E17
DEBRIS_EVERY = 6
DEBRIS_SPREAD = 48
DEBRIS_SHAKE = 6
SEED_FRAME_SHIFT = 8


# No music cue here, so the title theme plays on under the intro.
def roll(ram: bytearray, mode: int, cutscene: Cutscene) -> None:
    ram[MODE], ram[MODE_TIMER], ram[SHOT] = mode, cutscene.shots[0].frames, 0


def new_run(ram: bytearray) -> None:
    ram[LIVES], ram[LEVEL], ram[BEST_CHAIN] = START_LIVES, 0, 0
    set_word(ram, PARRIES, 0)
    set_triple(ram, SCORE, 0)
    set_triple(ram, TIMER, 0)
    ram[SPLITS : SPLITS + len(STAGES) * SPLIT_SIZE] = bytes(len(STAGES) * SPLIT_SIZE)


def enter_stage(ram: bytearray) -> None:
    begin_stage(ram)
    set_triple(ram, SPLIT, 0)
    switch(ram, INTRO, INTRO_FRAMES)


def title(ram: bytearray, held: int, pressed: int) -> None:
    if pressed & BEGIN:
        new_run(ram)
        roll(ram, STORY, story.INTRO)
    elif ram[UNLOCKED] and pressed & ENDLESS_BUTTON:
        begin_endless(ram, word(ram, RNG) ^ ram[FRAME] << SEED_FRAME_SHIFT)
        new_run(ram)
        enter_stage(ram)


def telling(ram: bytearray, held: int, pressed: int) -> None:
    if pressed & BEGIN or next_shot(ram, MODE_TIMER, SHOT, story.INTRO):
        enter_stage(ram)


def intro(ram: bytearray, held: int, pressed: int) -> None:
    if not ram[MODE_TIMER]:
        switch(ram, PLAY, 0)


def play(ram: bytearray, held: int, pressed: int) -> None:
    update_world(ram, held, pressed, True)
    set_triple(ram, SPLIT, min(TIMER_LIMIT, triple(ram, SPLIT) + 1))
    if ram[MODE] == PLAY and ship_hit(ram):
        crash(ram)


def dying(ram: bytearray, held: int, pressed: int) -> None:
    update_world(ram, held, pressed, False)
    set_triple(ram, SPLIT, min(TIMER_LIMIT, triple(ram, SPLIT) + 1))
    if ram[MODE_TIMER]:
        return
    if not ram[LIVES]:
        switch(ram, GAME_OVER, GAME_OVER_FRAMES)
        return
    ram[LIVES] -= 1
    respawn(ram)
    switch(ram, PLAY, 0)


def debris(ram: bytearray) -> None:
    if ram[MODE_TIMER] % DEBRIS_EVERY:
        return
    dx = next_random(ram, RNG) % DEBRIS_SPREAD - DEBRIS_SPREAD // 2
    dy = next_random(ram, RNG) % DEBRIS_SPREAD - DEBRIS_SPREAD // 2
    spark(ram, boss_x(ram) + dx, boss_y(ram) + dy // 2, BOOM if ram[MODE_TIMER] % 4 else BIG_BOOM)
    shake(ram, DEBRIS_SHAKE)


def record_split(ram: bytearray) -> None:
    set_triple(ram, SPLITS + ram[LEVEL] * SPLIT_SIZE, triple(ram, SPLIT))


def clear(ram: bytearray, held: int, pressed: int) -> None:
    update_world(ram, held, pressed, True)
    debris(ram)
    if ram[MODE_TIMER]:
        return
    if endless_on(ram):
        count_clear(ram)
    else:
        record_split(ram)
        ram[LEVEL] = min(FINAL_LEVEL, ram[LEVEL] + 1)
    enter_stage(ram)


def defeated(ram: bytearray, held: int, pressed: int) -> None:
    update_world(ram, held, pressed, True)
    debris(ram)
    if not ram[MODE_TIMER]:
        record_split(ram)
        roll(ram, OUTRO, story.OUTRO)
        signal(ram, MUSIC)


def ending(ram: bytearray, held: int, pressed: int) -> None:
    if pressed & BEGIN or next_shot(ram, MODE_TIMER, SHOT, story.OUTRO):
        switch(ram, WIN, WIN_RETURN_FRAMES)


def finished(ram: bytearray, held: int, pressed: int) -> None:
    if not ram[MODE_TIMER] and pressed & START:
        power_on(ram, True)


def game_over(ram: bytearray, held: int, pressed: int) -> None:
    if ram[MODE_TIMER] or endless_on(ram) and not pressed & START:
        return
    leave_endless(ram)
    switch(ram, TITLE, 0)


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
    switch(ram, TITLE, 0)


def advance(ram: bytearray, held: int, pressed: int) -> None:
    set_word(ram, SOUND_EVENTS, 0)
    ram[FRAME] = (ram[FRAME] + 1) & 0xFF
    ram[MODE_TIMER] = max(0, ram[MODE_TIMER] - 1)
    if ram[MODE] in TIMED:
        set_triple(ram, TIMER, min(TIMER_LIMIT, triple(ram, TIMER) + 1))
    if ram[MODE] in WORLD:
        tick_effects(ram, ram[FRAME])
    HANDLERS[ram[MODE]](ram, held, pressed)
