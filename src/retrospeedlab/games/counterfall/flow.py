from collections.abc import Callable

from retrospeedlab.games.counterfall import story
from retrospeedlab.games.counterfall.areas import AREAS
from retrospeedlab.games.counterfall.boss import boss_center
from retrospeedlab.games.counterfall.codes import (
    BLAST,
    CLEAR,
    DYING,
    EMBER,
    FINALE,
    INTRO,
    MUSIC,
    OUTRO,
    OVER,
    PLAY,
    SPARK,
    STORY,
    TIMED,
    TITLE,
    WIN,
    WORLD,
)
from retrospeedlab.games.counterfall.effects import burst, shake, signal, tick_effects
from retrospeedlab.games.counterfall.endless_flow import begin_endless, next_endless_level, out_of_lives, run_seed
from retrospeedlab.games.counterfall.hero import pull
from retrospeedlab.games.counterfall.layout import (
    AREA,
    AREA_DEATHS,
    AREA_SPLITS,
    DEATHS,
    ENDLESS,
    FLIPS,
    FRAME,
    GRAVITY,
    HERO_VX,
    HERO_VY,
    MODE,
    MODE_TIMER,
    RNG,
    ROOMS_SEEN,
    SHOT,
    SOUND_EVENTS,
    SPLIT,
    SPLIT_SIZE,
    TIMER,
    TRAIL,
    TRAIL_NEXT,
    UNLOCKED,
)
from retrospeedlab.games.counterfall.rooms import enter_room, respawn
from retrospeedlab.games.counterfall.tuning import INTRO_FRAMES, TIMER_LIMIT, WIN_RETURN_FRAMES
from retrospeedlab.games.counterfall.world import update_play
from retrospeedlab.games.counterfall.world_map import level_rooms
from retrospeedlab.games.shared.cutscene import Cutscene, next_shot
from retrospeedlab.games.shared.endless import ENDLESS_BUTTON
from retrospeedlab.games.shared.pad import BEGIN, START
from retrospeedlab.games.shared.ram import set_triple, set_word, triple

TITLE_SEED = 0xC0F7
TITLE_CUE = 1
SPLIT_MODES = frozenset({PLAY, DYING})
BLAST_EVERY = 9
BLAST_SHAKE = 8
BLAST_DRIFT = (-14, 8, 16, -6, 0, 12, -16, 4)
SPLITS_SIZE = len(AREAS) * SPLIT_SIZE


def switch(ram: bytearray, mode: int, frames: int) -> None:
    ram[MODE], ram[MODE_TIMER] = mode, frames


def cue(ram: bytearray, mode: int, frames: int) -> None:
    switch(ram, mode, frames)
    signal(ram, MUSIC)


# No music cue here, so the title theme plays on under the intro.
def roll(ram: bytearray, mode: int, cutscene: Cutscene) -> None:
    ram[MODE], ram[MODE_TIMER], ram[SHOT] = mode, cutscene.shots[0].frames, 0


def new_run(ram: bytearray) -> None:
    ram[AREA] = 0
    set_word(ram, DEATHS, 0)
    set_word(ram, FLIPS, 0)
    set_triple(ram, TIMER, 0)
    ram[AREA_SPLITS : AREA_SPLITS + SPLITS_SIZE] = bytes(SPLITS_SIZE)
    ram[AREA_DEATHS : AREA_DEATHS + len(AREAS)] = bytes(len(AREAS))


def new_game(ram: bytearray) -> None:
    new_run(ram)
    cue(ram, INTRO, INTRO_FRAMES)


def begin_area(ram: bytearray) -> None:
    start = level_rooms(ram)[0].start
    if start is None:
        raise ValueError(f"Area {ram[AREA]} has no start in its first room")
    ram[GRAVITY] = 0
    set_word(ram, HERO_VX, 0)
    set_word(ram, HERO_VY, 0)
    set_word(ram, ROOMS_SEEN, 0)
    set_triple(ram, SPLIT, 0)
    ram[TRAIL:TRAIL_NEXT] = bytes(TRAIL_NEXT - TRAIL)
    enter_room(ram, 0, *start)
    switch(ram, PLAY, 0)


def title(ram: bytearray, held: int, pressed: int) -> None:
    if ram[MODE_TIMER] == TITLE_CUE:
        signal(ram, MUSIC)
    if pressed & BEGIN:
        new_run(ram)
        roll(ram, STORY, story.INTRO)
    elif pressed & ENDLESS_BUTTON and ram[UNLOCKED]:
        start_endless(ram)


def start_endless(ram: bytearray) -> None:
    seed = run_seed(ram)
    new_game(ram)
    begin_endless(ram, seed)


def telling(ram: bytearray, held: int, pressed: int) -> None:
    if pressed & BEGIN or next_shot(ram, MODE_TIMER, SHOT, story.INTRO):
        cue(ram, INTRO, INTRO_FRAMES)


def intro(ram: bytearray, held: int, pressed: int) -> None:
    if not ram[MODE_TIMER]:
        begin_area(ram)


def dying(ram: bytearray, held: int, pressed: int) -> None:
    if ram[MODE_TIMER]:
        return
    if ram[ENDLESS] and out_of_lives(ram):
        cue(ram, OVER, WIN_RETURN_FRAMES)
        return
    respawn(ram)
    switch(ram, PLAY, 0)


def clear(ram: bytearray, held: int, pressed: int) -> None:
    if ram[MODE_TIMER]:
        return
    if ram[ENDLESS]:
        next_endless_level(ram)
    else:
        ram[AREA] += 1
    cue(ram, INTRO, INTRO_FRAMES)


def finale(ram: bytearray, held: int, pressed: int) -> None:
    if ram[MODE_TIMER] % BLAST_EVERY == 0:
        x, y = boss_center(ram)
        step = ram[MODE_TIMER] // BLAST_EVERY
        center = (x + BLAST_DRIFT[step % len(BLAST_DRIFT)], y + BLAST_DRIFT[(step + 3) % len(BLAST_DRIFT)])
        burst(ram, center, SPARK, 6, 12)
        burst(ram, center, EMBER, 4, 8)
        shake(ram, BLAST_SHAKE)
        signal(ram, BLAST)
    if not ram[MODE_TIMER]:
        roll(ram, OUTRO, story.OUTRO)
        signal(ram, MUSIC)


def ending(ram: bytearray, held: int, pressed: int) -> None:
    if pressed & BEGIN or next_shot(ram, MODE_TIMER, SHOT, story.OUTRO):
        cue(ram, WIN, WIN_RETURN_FRAMES)


def finished(ram: bytearray, held: int, pressed: int) -> None:
    if not ram[MODE_TIMER] and pressed & START:
        ram[UNLOCKED] = 1
        cue(ram, TITLE, 0)


def game_over(ram: bytearray, held: int, pressed: int) -> None:
    if not ram[MODE_TIMER] and pressed & START:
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
    OVER: game_over,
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
        tick_effects(ram, pull(ram))
    HANDLERS[mode](ram, held, pressed)
