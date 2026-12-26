from collections.abc import Callable

from retrospeedlab.games.keytooth import story
from retrospeedlab.games.keytooth.boss import boss_point
from retrospeedlab.games.keytooth.codes import (
    BREAK,
    CLEAR,
    DEFEAT,
    EMBER,
    INTRO,
    MUSIC,
    OUTRO,
    OVER,
    PLAY,
    SHATTER,
    SHIFT,
    SPARK,
    STORY,
    TIMED,
    TITLE,
    WIN,
    WORLD,
)
from retrospeedlab.games.keytooth.effects import burst, shake, signal, tick_effects
from retrospeedlab.games.keytooth.endless_run import close_endless, next_floor, open_endless
from retrospeedlab.games.keytooth.floors import FLOORS
from retrospeedlab.games.keytooth.layout import (
    DEPTH,
    DOORS,
    ENDLESS_SEED,
    ENTRY_RELICS,
    ENTRY_TEETH,
    FLOOR_SPLITS,
    FRAME,
    KILLS,
    MODE,
    MODE_TIMER,
    RELICS,
    RNG,
    SHATTERS,
    SHOT,
    SOUND_EVENTS,
    SPLIT,
    SPLIT_SIZE,
    TEETH,
    TIMER,
    UNLOCKED,
)
from retrospeedlab.games.keytooth.rooms import begin_floor
from retrospeedlab.games.keytooth.stage import in_endless
from retrospeedlab.games.keytooth.tuning import (
    INTRO_FRAMES,
    OVER_RETURN_FRAMES,
    RESPAWN_TEETH,
    START_TEETH,
    TIMER_LIMIT,
    WIN_RETURN_FRAMES,
)
from retrospeedlab.games.keytooth.world import update_play
from retrospeedlab.games.shared.cutscene import Cutscene, next_shot
from retrospeedlab.games.shared.endless import ENDLESS_BUTTON
from retrospeedlab.games.shared.lcg import next_random
from retrospeedlab.games.shared.pad import BEGIN, START
from retrospeedlab.games.shared.ram import set_triple, set_word, triple, word

TITLE_SEED = 0x7EE7
CAMPAIGN_SEED = 0x0C1E
TITLE_CUE = 1
SPLIT_MODES = frozenset({PLAY, SHIFT, SHATTER})
BLAST_EVERY = 10
BLAST_SHAKE = 6
BLAST_SPREAD = 9
BLAST_DRIFT = (-12, 6, 14, -4, 0, 10, -14, 3)
SPLIT_BYTES = len(FLOORS) * SPLIT_SIZE
BYTE = 0xFF


def cue(ram: bytearray, mode: int, frames: int) -> None:
    ram[MODE], ram[MODE_TIMER] = mode, frames
    signal(ram, MUSIC)


def new_run(ram: bytearray) -> None:
    ram[DEPTH], ram[TEETH], ram[RELICS], ram[SHATTERS], ram[DOORS] = 0, START_TEETH, 0, 0, 0
    set_word(ram, KILLS, 0)
    set_triple(ram, TIMER, 0)
    ram[FLOOR_SPLITS : FLOOR_SPLITS + SPLIT_BYTES] = bytes(SPLIT_BYTES)


# Seeding as the floor card opens keeps the campaign's randomness the same however long the intro ran.
def first_floor(ram: bytearray) -> None:
    set_word(ram, RNG, word(ram, ENDLESS_SEED) if in_endless(ram) else CAMPAIGN_SEED)
    cue(ram, INTRO, INTRO_FRAMES)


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
        open_endless(ram)
        new_run(ram)
        first_floor(ram)


def telling(ram: bytearray, held: int, pressed: int) -> None:
    if pressed & BEGIN or next_shot(ram, MODE_TIMER, SHOT, story.INTRO):
        first_floor(ram)


def intro(ram: bytearray, held: int, pressed: int) -> None:
    if not ram[MODE_TIMER]:
        begin_floor(ram)


def shift(ram: bytearray, held: int, pressed: int) -> None:
    if not ram[MODE_TIMER]:
        ram[MODE] = PLAY


def shattered(ram: bytearray, held: int, pressed: int) -> None:
    if ram[MODE_TIMER]:
        return
    if in_endless(ram):
        cue(ram, OVER, OVER_RETURN_FRAMES)
        return
    ram[TEETH], ram[RELICS] = max(ram[ENTRY_TEETH], RESPAWN_TEETH), ram[ENTRY_RELICS]
    begin_floor(ram)


def clear(ram: bytearray, held: int, pressed: int) -> None:
    if ram[MODE_TIMER]:
        return
    if in_endless(ram):
        next_floor(ram)
    else:
        ram[DEPTH] += 1
    cue(ram, INTRO, INTRO_FRAMES)


def defeat(ram: bytearray, held: int, pressed: int) -> None:
    if ram[MODE_TIMER] % BLAST_EVERY == 0:
        x, y = boss_point(ram)
        step = ram[MODE_TIMER] // BLAST_EVERY
        x, y = x + BLAST_DRIFT[step % len(BLAST_DRIFT)], y + BLAST_DRIFT[(step + 3) % len(BLAST_DRIFT)]
        burst(ram, x, y, EMBER if step % 2 else SPARK, BLAST_SPREAD)
        shake(ram, BLAST_SHAKE)
        signal(ram, BREAK)
    if not ram[MODE_TIMER]:
        roll(ram, OUTRO, story.OUTRO)


def ending(ram: bytearray, held: int, pressed: int) -> None:
    if pressed & BEGIN or next_shot(ram, MODE_TIMER, SHOT, story.OUTRO):
        cue(ram, WIN, WIN_RETURN_FRAMES)


def finished(ram: bytearray, held: int, pressed: int) -> None:
    if not ram[MODE_TIMER] and pressed & START:
        ram[UNLOCKED] = 1
        cue(ram, TITLE, 0)


def over(ram: bytearray, held: int, pressed: int) -> None:
    if not ram[MODE_TIMER] and pressed & START:
        close_endless(ram)
        cue(ram, TITLE, 0)


HANDLERS: dict[int, Callable[[bytearray, int, int], None]] = {
    TITLE: title,
    STORY: telling,
    INTRO: intro,
    PLAY: update_play,
    SHIFT: shift,
    SHATTER: shattered,
    CLEAR: clear,
    DEFEAT: defeat,
    OUTRO: ending,
    WIN: finished,
    OVER: over,
}


def power_on(ram: bytearray, unlocked: bool) -> None:
    ram[:] = bytes(len(ram))
    set_word(ram, RNG, TITLE_SEED)
    ram[UNLOCKED] = int(unlocked)
    ram[MODE], ram[MODE_TIMER] = TITLE, TITLE_CUE + 1


def advance(ram: bytearray, held: int, pressed: int) -> None:
    set_word(ram, SOUND_EVENTS, 0)
    ram[FRAME] = (ram[FRAME] + 1) & BYTE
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
