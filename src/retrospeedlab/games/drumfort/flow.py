from collections.abc import Callable

from retrospeedlab.games.drumfort import story
from retrospeedlab.games.drumfort.codes import (
    BIG_BOOM,
    BOOM,
    BOOMED,
    CLEAR,
    DEFEATED,
    GAME_OVER,
    INTRO,
    MUSIC,
    OUTRO,
    PLAY,
    RING,
    STORY,
    TIMED,
    TITLE,
    WIN,
    WORLD,
)
from retrospeedlab.games.drumfort.effects import flash, shake, signal, spark, tick_effects
from retrospeedlab.games.drumfort.grid import lane_foot
from retrospeedlab.games.drumfort.layout import (
    BOSS_DOWN,
    BOSS_LANE,
    BOSS_X,
    CALLS,
    ENDLESS,
    ENDLESS_CLEARS,
    ENDLESS_SEED,
    FRAME,
    KILLS,
    LEVEL,
    LOCKS,
    MODE,
    MODE_TIMER,
    RNG,
    SCORE,
    SHOT,
    SOUND_EVENTS,
    SPINS,
    SPLIT,
    SPLIT_SIZE,
    SPLITS,
    TIMER,
    TURNS,
    UNLOCK,
)
from retrospeedlab.games.drumfort.modes import switch
from retrospeedlab.games.drumfort.stages import FINAL_LEVEL, STAGES
from retrospeedlab.games.drumfort.tuning import (
    CLEAR_FRAMES,
    DEBRIS_EVERY,
    DEBRIS_SPREAD,
    DEFEATED_FRAMES,
    FALL_FRAMES,
    FLASH_FRAMES,
    GAME_OVER_FRAMES,
    INTRO_FRAMES,
    SHAKE_BOSS,
    SHAKE_STOMP,
    WIN_RETURN_FRAMES,
)
from retrospeedlab.games.drumfort.world import begin_stage, stage_cleared, update_world
from retrospeedlab.games.shared.cutscene import Cutscene, next_shot
from retrospeedlab.games.shared.endless import ENDLESS_BUTTON
from retrospeedlab.games.shared.lcg import next_random
from retrospeedlab.games.shared.pad import BEGIN, START
from retrospeedlab.games.shared.ram import set_triple, set_word, triple, word

TIMER_LIMIT = 0xFFFFFF
CLEARS_LIMIT = 0xFFFF
SEED_SHIFT = 8
TITLE_SEED = 0x4D21
BOSS_RISE = 14
COLLAPSE_OFFSETS = (-16, 0, 16)


# No music cue here, so the title theme plays on under the intro.
def roll(ram: bytearray, mode: int, cutscene: Cutscene) -> None:
    ram[MODE], ram[MODE_TIMER], ram[SHOT] = mode, cutscene.shots[0].frames, 0


def new_run(ram: bytearray) -> None:
    ram[LEVEL], ram[CALLS] = 0, 0
    for address in (KILLS, SPINS, TURNS):
        set_word(ram, address, 0)
    set_triple(ram, SCORE, 0)
    set_triple(ram, TIMER, 0)
    ram[SPLITS : SPLITS + len(STAGES) * SPLIT_SIZE] = bytes(len(STAGES) * SPLIT_SIZE)


def enter_stage(ram: bytearray) -> None:
    begin_stage(ram)
    set_triple(ram, SPLIT, 0)
    switch(ram, INTRO, INTRO_FRAMES)


def count_split(ram: bytearray) -> None:
    set_triple(ram, SPLIT, min(TIMER_LIMIT, triple(ram, SPLIT) + 1))


def record_split(ram: bytearray) -> None:
    set_triple(ram, SPLITS + ram[LEVEL] * SPLIT_SIZE, triple(ram, SPLIT))


def new_endless(ram: bytearray) -> None:
    set_word(ram, ENDLESS_SEED, ram[FRAME] << SEED_SHIFT | ram[TIMER])
    set_word(ram, ENDLESS_CLEARS, 0)
    ram[ENDLESS] = 1
    new_run(ram)
    enter_stage(ram)


def title(ram: bytearray, held: int, pressed: int) -> None:
    if pressed & BEGIN:
        new_run(ram)
        roll(ram, STORY, story.INTRO)
    elif ram[UNLOCK] and pressed & ENDLESS_BUTTON:
        new_endless(ram)


def telling(ram: bytearray, held: int, pressed: int) -> None:
    if pressed & BEGIN or next_shot(ram, MODE_TIMER, SHOT, story.INTRO):
        enter_stage(ram)


def intro(ram: bytearray, held: int, pressed: int) -> None:
    count_split(ram)
    if not ram[MODE_TIMER]:
        switch(ram, PLAY, 0)


def play(ram: bytearray, held: int, pressed: int) -> None:
    update_world(ram, held, pressed)
    count_split(ram)
    if not ram[LOCKS]:
        switch(ram, GAME_OVER, GAME_OVER_FRAMES)
    elif ram[BOSS_DOWN]:
        record_split(ram)
        switch(ram, DEFEATED, DEFEATED_FRAMES)
    elif stage_cleared(ram):
        record_split(ram)
        switch(ram, CLEAR, CLEAR_FRAMES)


def clear(ram: bytearray, held: int, pressed: int) -> None:
    if ram[MODE_TIMER]:
        return
    if ram[ENDLESS]:
        set_word(ram, ENDLESS_CLEARS, min(CLEARS_LIMIT, word(ram, ENDLESS_CLEARS) + 1))
    else:
        ram[LEVEL] = min(FINAL_LEVEL, ram[LEVEL] + 1)
    enter_stage(ram)


def debris(ram: bytearray) -> None:
    if ram[MODE_TIMER] % DEBRIS_EVERY:
        return
    dx = next_random(ram, RNG) % DEBRIS_SPREAD - DEBRIS_SPREAD // 2
    dy = next_random(ram, RNG) % DEBRIS_SPREAD - DEBRIS_SPREAD // 2
    y = lane_foot(ram[BOSS_LANE]) - BOSS_RISE + dy // 2
    spark(ram, ram[BOSS_X] + dx, y, BOOM if ram[MODE_TIMER] % 3 else BIG_BOOM)
    shake(ram, SHAKE_STOMP)


def collapse(ram: bytearray) -> None:
    y = lane_foot(ram[BOSS_LANE]) - BOSS_RISE
    for offset in COLLAPSE_OFFSETS:
        spark(ram, ram[BOSS_X] + offset, y + offset // 2, BIG_BOOM)
    spark(ram, ram[BOSS_X], y, RING)
    shake(ram, SHAKE_BOSS)
    flash(ram, FLASH_FRAMES * 2)
    signal(ram, BOOMED)


def defeated(ram: bytearray, held: int, pressed: int) -> None:
    if ram[MODE_TIMER] > FALL_FRAMES:
        debris(ram)
    elif ram[MODE_TIMER] == FALL_FRAMES:
        collapse(ram)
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
        ram[ENDLESS] = 0
        switch(ram, TITLE, 0)


HANDLERS: dict[int, Callable[[bytearray, int, int], None]] = {
    TITLE: title,
    STORY: telling,
    INTRO: intro,
    PLAY: play,
    CLEAR: clear,
    DEFEATED: defeated,
    OUTRO: ending,
    WIN: finished,
    GAME_OVER: game_over,
}


def power_on(ram: bytearray, unlocked: bool) -> None:
    ram[:] = bytes(len(ram))
    set_word(ram, RNG, TITLE_SEED)
    ram[UNLOCK] = unlocked
    switch(ram, TITLE, 0)


def advance(ram: bytearray, held: int, pressed: int) -> None:
    set_triple(ram, SOUND_EVENTS, 0)
    ram[FRAME] = (ram[FRAME] + 1) & 0xFF
    ram[MODE_TIMER] = max(0, ram[MODE_TIMER] - 1)
    if ram[MODE] in TIMED:
        set_triple(ram, TIMER, min(TIMER_LIMIT, triple(ram, TIMER) + 1))
    if ram[MODE] in WORLD:
        tick_effects(ram, ram[FRAME])
    HANDLERS[ram[MODE]](ram, held, pressed)
