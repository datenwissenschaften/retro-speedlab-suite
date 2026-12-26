from collections.abc import Callable

from retrospeedlab.games.cinderhook import story
from retrospeedlab.games.cinderhook.boss import boss_center
from retrospeedlab.games.cinderhook.checkpoints import begin_stage, respawn
from retrospeedlab.games.cinderhook.codes import (
    BLAST,
    CLEAR,
    DYING,
    FINALE,
    INTRO,
    MUSIC,
    OUTRO,
    OVER,
    PLAY,
    STAR,
    STEAM,
    STORY,
    TIMED,
    TITLE,
    WIN,
    WORLD,
)
from retrospeedlab.games.cinderhook.courses import current_course
from retrospeedlab.games.cinderhook.effects import burst, shake, signal, tick_effects
from retrospeedlab.games.cinderhook.endless_run import begin_endless, next_endless_level, spend_life
from retrospeedlab.games.cinderhook.layout import (
    BEST_CHAIN,
    DEATHS,
    ENDLESS,
    FRAME,
    HOOKS,
    MODE,
    MODE_TIMER,
    RNG,
    SHOT,
    SOUND_EVENTS,
    SPLIT,
    STAGE,
    STAGE_DEATHS,
    STAGE_SPLITS,
    TIMER,
    UNLOCKED,
)
from retrospeedlab.games.cinderhook.stages import STAGES
from retrospeedlab.games.cinderhook.tuning import (
    INTRO_FRAMES,
    OVER_LOCK_FRAMES,
    TILE,
    TIMER_LIMIT,
    VIEW_HEIGHT,
    WIN_LOCK_FRAMES,
)
from retrospeedlab.games.cinderhook.world import update_play
from retrospeedlab.games.shared.cutscene import Cutscene, next_shot
from retrospeedlab.games.shared.endless import ENDLESS_BUTTON
from retrospeedlab.games.shared.lcg import next_random
from retrospeedlab.games.shared.pad import BEGIN, START
from retrospeedlab.games.shared.ram import set_triple, set_word, triple

TITLE_SEED = 0xC1DE
TITLE_CUE = 1
SPLIT_MODES = frozenset({PLAY, DYING})
BLAST_EVERY = 9
FIREWORK_EVERY = 12
BLAST_DRIFT = (-18, 10, 22, -8, 0, 14, -20, 6)
SPLITS_SIZE = len(STAGES) * 3
SKY_BAND = VIEW_HEIGHT // 2
GOAL_SPREAD = 96


def switch(ram: bytearray, mode: int, frames: int) -> None:
    ram[MODE], ram[MODE_TIMER] = mode, frames


def cue(ram: bytearray, mode: int, frames: int) -> None:
    switch(ram, mode, frames)
    signal(ram, MUSIC)


def new_run(ram: bytearray) -> None:
    ram[STAGE], ram[BEST_CHAIN] = 0, 0
    set_word(ram, DEATHS, 0)
    set_word(ram, HOOKS, 0)
    set_triple(ram, TIMER, 0)
    ram[STAGE_SPLITS : STAGE_SPLITS + SPLITS_SIZE] = bytes(SPLITS_SIZE)
    ram[STAGE_DEATHS : STAGE_DEATHS + len(STAGES)] = bytes(len(STAGES))


# No music cue here, so the title theme plays on under the intro.
def roll(ram: bytearray, mode: int, cutscene: Cutscene) -> None:
    ram[MODE], ram[MODE_TIMER], ram[SHOT] = mode, cutscene.shots[0].frames, 0


def title(ram: bytearray, held: int, pressed: int) -> None:
    if ram[MODE_TIMER] == TITLE_CUE:
        signal(ram, MUSIC)
    if pressed & BEGIN:
        new_run(ram)
        roll(ram, STORY, story.INTRO)
    elif pressed & ENDLESS_BUTTON and ram[UNLOCKED]:
        begin_endless(ram)
        new_run(ram)
        cue(ram, INTRO, INTRO_FRAMES)


def telling(ram: bytearray, held: int, pressed: int) -> None:
    if pressed & BEGIN or next_shot(ram, MODE_TIMER, SHOT, story.INTRO):
        cue(ram, INTRO, INTRO_FRAMES)


def intro(ram: bytearray, held: int, pressed: int) -> None:
    if not ram[MODE_TIMER]:
        begin_stage(ram)
        switch(ram, PLAY, 0)


def dying(ram: bytearray, held: int, pressed: int) -> None:
    if ram[MODE_TIMER]:
        return
    if ram[ENDLESS] and spend_life(ram):
        cue(ram, OVER, OVER_LOCK_FRAMES)
        return
    respawn(ram)
    switch(ram, PLAY, 0)


def firework(ram: bytearray, center: tuple[int, int]) -> None:
    burst(ram, center, STAR, 10, 14)
    signal(ram, BLAST)


def clear(ram: bytearray, held: int, pressed: int) -> None:
    if ram[MODE_TIMER] % FIREWORK_EVERY == 0:
        goal = current_course(ram).goal_x + 2 * TILE
        x = goal - GOAL_SPREAD // 2 + next_random(ram, RNG) * GOAL_SPREAD // 256
        firework(ram, (x, SKY_BAND // 2 + next_random(ram, RNG) % SKY_BAND))
    if ram[MODE_TIMER]:
        return
    if ram[ENDLESS]:
        next_endless_level(ram)
    else:
        ram[STAGE] += 1
    cue(ram, INTRO, INTRO_FRAMES)


def finale(ram: bytearray, held: int, pressed: int) -> None:
    if ram[MODE_TIMER] % BLAST_EVERY == 0:
        x, y = boss_center(ram)
        step = ram[MODE_TIMER] // BLAST_EVERY
        center = (x + BLAST_DRIFT[step % len(BLAST_DRIFT)], y + BLAST_DRIFT[(step + 3) % len(BLAST_DRIFT)])
        firework(ram, center)
        burst(ram, center, STEAM, 4, 8)
        shake(ram, 6)
    if not ram[MODE_TIMER]:
        roll(ram, OUTRO, story.OUTRO)


def ending(ram: bytearray, held: int, pressed: int) -> None:
    if pressed & BEGIN or next_shot(ram, MODE_TIMER, SHOT, story.OUTRO):
        cue(ram, WIN, WIN_LOCK_FRAMES)


def finished(ram: bytearray, held: int, pressed: int) -> None:
    if pressed & START and not ram[MODE_TIMER]:
        ram[UNLOCKED] = 1
        cue(ram, TITLE, 0)


def over(ram: bytearray, held: int, pressed: int) -> None:
    if pressed & START and not ram[MODE_TIMER]:
        ram[ENDLESS] = 0
        cue(ram, TITLE, 0)


HANDLERS: dict[int, Callable[[bytearray, int, int], None]] = {
    TITLE: title,
    STORY: telling,
    INTRO: intro,
    PLAY: update_play,
    DYING: dying,
    CLEAR: clear,
    FINALE: finale,
    OUTRO: ending,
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
    mode = ram[MODE]
    ram[MODE_TIMER] = max(0, ram[MODE_TIMER] - 1)
    if mode in TIMED:
        set_triple(ram, TIMER, min(TIMER_LIMIT, triple(ram, TIMER) + 1))
    if mode in SPLIT_MODES:
        set_triple(ram, SPLIT, min(TIMER_LIMIT, triple(ram, SPLIT) + 1))
    if mode in WORLD:
        tick_effects(ram)
    HANDLERS[mode](ram, held, pressed)
