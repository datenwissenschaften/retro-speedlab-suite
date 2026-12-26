from collections.abc import Callable

from retrospeedlab.games.deepset import story
from retrospeedlab.games.deepset.body import place_hero
from retrospeedlab.games.deepset.boss import boss_center, wake_boss
from retrospeedlab.games.deepset.codes import (
    BOSS_HIT,
    CLEAR,
    DYING,
    EMBER,
    ENDED,
    FINALE,
    INTRO,
    MUSIC,
    OUTRO,
    PLAY,
    SPARK,
    STORY,
    TIMED,
    TITLE,
    WIN,
    WORLD,
)
from retrospeedlab.games.deepset.depths import current_depth, in_nest
from retrospeedlab.games.deepset.effects import burst, shake, signal, tick_effects
from retrospeedlab.games.deepset.endless import enter_endless, in_endless, lose_life, next_level, run_seed
from retrospeedlab.games.deepset.foes import wake_foes
from retrospeedlab.games.deepset.grid import SPAWN
from retrospeedlab.games.deepset.layout import (
    AMMO,
    BEST_COMBO,
    CHECK_X,
    CHECK_Y,
    COMBO,
    CRUMBLED,
    CRUMBLED_BYTES,
    DEATHS,
    DEPTH,
    DEPTH_CLOCK,
    DEPTH_DEATHS,
    DEPTH_SPLITS,
    DIVING,
    ENDLESS,
    FIRE_ARMED,
    FOE_SIZE,
    FOE_SLOTS,
    FOES,
    FRAME,
    GROUNDED,
    HERO_VX,
    HERO_VY,
    HP,
    IFRAMES,
    JUMP_HELD,
    KILLS,
    LANTERN_BYTES,
    LANTERNS_LIT,
    MODE,
    MODE_TIMER,
    PAVED,
    PAVED_BYTES,
    PAVES,
    RNG,
    SHOT,
    SHOTS,
    SOUND_EVENTS,
    SPLIT,
    SPLIT_SIZE,
    TIMER,
    TRAIL,
    TRAIL_NEXT,
    UNLOCKED,
)
from retrospeedlab.games.deepset.mortar import clear_globs
from retrospeedlab.games.deepset.pellets import clear_pellets
from retrospeedlab.games.deepset.plans import PLANS
from retrospeedlab.games.deepset.tuning import (
    INTRO_FRAMES,
    MAX_AMMO,
    MAX_HP,
    MERCY_FRAMES,
    TIMER_LIMIT,
    WIN_LOCK_FRAMES,
)
from retrospeedlab.games.deepset.world import update_play
from retrospeedlab.games.shared.cutscene import Cutscene, next_shot
from retrospeedlab.games.shared.endless import ENDLESS_BUTTON
from retrospeedlab.games.shared.pad import BEGIN, START
from retrospeedlab.games.shared.ram import set_triple, set_word, triple, word

TITLE_SEED = 0xDEE5
TITLE_CUE = 1
SPLIT_MODES = frozenset({PLAY, DYING})
BLAST_EVERY = 8
BLAST_SHAKE = 8
BLAST_DRIFT = (-18, 10, 20, -8, 0, 14, -20, 6)
SPLITS_SIZE = len(PLANS) * SPLIT_SIZE
COUNTERS = (DEATHS, SHOTS, KILLS, PAVES)


def zero(ram: bytearray, start: int, size: int) -> None:
    ram[start : start + size] = bytes(size)


def switch(ram: bytearray, mode: int, frames: int) -> None:
    ram[MODE], ram[MODE_TIMER] = mode, frames


def cue(ram: bytearray, mode: int, frames: int) -> None:
    switch(ram, mode, frames)
    signal(ram, MUSIC)


def new_run(ram: bytearray) -> None:
    ram[DEPTH], ram[BEST_COMBO] = 0, 0
    for counter in COUNTERS:
        set_word(ram, counter, 0)
    set_triple(ram, TIMER, 0)
    zero(ram, DEPTH_SPLITS, SPLITS_SIZE)
    zero(ram, DEPTH_DEATHS, len(PLANS))


# No music cue here, so the title theme plays on under the intro.
def roll(ram: bytearray, mode: int, cutscene: Cutscene) -> None:
    ram[MODE], ram[MODE_TIMER], ram[SHOT] = mode, cutscene.shots[0].frames, 0


def respawn(ram: bytearray) -> None:
    place_hero(ram, word(ram, CHECK_X), word(ram, CHECK_Y))
    set_word(ram, HERO_VX, 0)
    set_word(ram, HERO_VY, 0)
    ram[HP], ram[AMMO], ram[IFRAMES], ram[COMBO] = MAX_HP, MAX_AMMO, MERCY_FRAMES, 0
    ram[DIVING], ram[GROUNDED], ram[FIRE_ARMED], ram[JUMP_HELD] = 0, 0, 0, 0
    clear_globs(ram)
    clear_pellets(ram)


def begin_depth(ram: bytearray) -> None:
    zero(ram, PAVED, PAVED_BYTES)
    zero(ram, CRUMBLED, CRUMBLED_BYTES)
    zero(ram, LANTERNS_LIT, LANTERN_BYTES)
    zero(ram, FOES, FOE_SLOTS * FOE_SIZE)
    zero(ram, TRAIL, TRAIL_NEXT - TRAIL)
    wake_foes(ram, current_depth(ram))
    if in_nest(ram):
        wake_boss(ram)
    set_word(ram, DEPTH_CLOCK, 0)
    set_triple(ram, SPLIT, 0)
    set_word(ram, CHECK_X, SPAWN[0])
    set_word(ram, CHECK_Y, SPAWN[1])
    respawn(ram)
    ram[IFRAMES] = 0
    switch(ram, PLAY, 0)


def title(ram: bytearray, held: int, pressed: int) -> None:
    if ram[MODE_TIMER] == TITLE_CUE:
        signal(ram, MUSIC)
    if pressed & BEGIN:
        new_run(ram)
        roll(ram, STORY, story.INTRO)
    elif pressed & ENDLESS_BUTTON and ram[UNLOCKED]:
        seed = run_seed(ram)
        new_run(ram)
        cue(ram, INTRO, INTRO_FRAMES)
        enter_endless(ram, seed)


def telling(ram: bytearray, held: int, pressed: int) -> None:
    if pressed & BEGIN or next_shot(ram, MODE_TIMER, SHOT, story.INTRO):
        cue(ram, INTRO, INTRO_FRAMES)


def intro(ram: bytearray, held: int, pressed: int) -> None:
    if not ram[MODE_TIMER]:
        begin_depth(ram)


def dying(ram: bytearray, held: int, pressed: int) -> None:
    if ram[MODE_TIMER]:
        return
    if in_endless(ram) and lose_life(ram):
        cue(ram, ENDED, WIN_LOCK_FRAMES)
        return
    respawn(ram)
    switch(ram, PLAY, 0)


def clear(ram: bytearray, held: int, pressed: int) -> None:
    if ram[MODE_TIMER]:
        return
    if in_endless(ram):
        next_level(ram)
    else:
        ram[DEPTH] += 1
    cue(ram, INTRO, INTRO_FRAMES)


def finale(ram: bytearray, held: int, pressed: int) -> None:
    if ram[MODE_TIMER] % BLAST_EVERY == 0:
        x, y = boss_center(ram)
        step = ram[MODE_TIMER] // BLAST_EVERY
        center = (x + BLAST_DRIFT[step % len(BLAST_DRIFT)], y + BLAST_DRIFT[(step + 3) % len(BLAST_DRIFT)])
        burst(ram, center, SPARK, 6, 12)
        burst(ram, center, EMBER, 4, 8)
        shake(ram, BLAST_SHAKE)
        signal(ram, BOSS_HIT)
    if not ram[MODE_TIMER]:
        roll(ram, OUTRO, story.OUTRO)


def ending(ram: bytearray, held: int, pressed: int) -> None:
    if pressed & BEGIN or next_shot(ram, MODE_TIMER, SHOT, story.OUTRO):
        cue(ram, WIN, WIN_LOCK_FRAMES)


def finished(ram: bytearray, held: int, pressed: int) -> None:
    if pressed & START and not ram[MODE_TIMER]:
        ram[UNLOCKED] = 1
        cue(ram, TITLE, 0)


def ended(ram: bytearray, held: int, pressed: int) -> None:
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
    ENDED: ended,
}


def power_on(ram: bytearray, unlocked: bool) -> None:
    ram[:] = bytes(len(ram))
    ram[UNLOCKED] = int(unlocked)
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
