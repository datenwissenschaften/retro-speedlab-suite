from collections.abc import Callable

from retrospeedlab.games.embercairn import story
from retrospeedlab.games.embercairn.boss import boss_point
from retrospeedlab.games.embercairn.codes import (
    BREAK,
    CINDER,
    CLEAR,
    DEFEAT,
    INTRO,
    MUSIC,
    OUTRO,
    OVER,
    PICK,
    PLAY,
    SNUFF,
    SPARK,
    STORY,
    TIMED,
    TITLE,
    WIN,
    WORLD,
)
from retrospeedlab.games.embercairn.effects import burst, shake, signal, tick_effects
from retrospeedlab.games.embercairn.endless_run import close_endless, open_endless
from retrospeedlab.games.embercairn.layout import (
    ENDLESS_SEED,
    FRAME,
    KILLS,
    MAX_WARMTH,
    MODE,
    MODE_TIMER,
    NIGHT,
    NIGHT_SPLITS,
    PENDING,
    RANK,
    RNG,
    SHOT,
    SNUFFS,
    SOUND_EVENTS,
    SPLIT,
    SPLIT_SIZE,
    TIMER,
    TOTAL,
    UNLOCKED,
    UPGRADES,
)
from retrospeedlab.games.embercairn.night import begin_night, save_entry
from retrospeedlab.games.embercairn.nights import NIGHTS
from retrospeedlab.games.embercairn.stage import in_endless
from retrospeedlab.games.embercairn.tuning import (
    INTRO_FRAMES,
    OVER_RETURN_FRAMES,
    START_WARMTH,
    TIMER_LIMIT,
    WIN_RETURN_FRAMES,
)
from retrospeedlab.games.embercairn.upgrades import update_pick
from retrospeedlab.games.embercairn.world import update_play
from retrospeedlab.games.shared.cutscene import Cutscene, next_shot
from retrospeedlab.games.shared.endless import ENDLESS_BUTTON
from retrospeedlab.games.shared.lcg import next_random
from retrospeedlab.games.shared.pad import BEGIN, START
from retrospeedlab.games.shared.ram import set_triple, set_word, triple, word

TITLE_SEED = 0x7A11
CAMPAIGN_SEED = 0x0E3B
TITLE_CUE = 1
SPLIT_MODES = frozenset({PLAY, PICK, SNUFF})
BLAST_EVERY = 10
BLAST_SHAKE = 6
BLAST_SPREAD = 10
BLAST_DRIFT = (-14, 6, 16, -4, 0, 12, -16, 3)
SPLIT_BYTES = len(NIGHTS) * SPLIT_SIZE
RUN_BYTES = PENDING + 1 - UPGRADES
BYTE = 0xFF


def cue(ram: bytearray, mode: int, frames: int) -> None:
    ram[MODE], ram[MODE_TIMER] = mode, frames
    signal(ram, MUSIC)


def new_run(ram: bytearray) -> None:
    ram[NIGHT], ram[SNUFFS], ram[MAX_WARMTH], ram[RANK] = 0, 0, START_WARMTH, 0
    set_word(ram, TOTAL, 0)
    ram[UPGRADES : UPGRADES + RUN_BYTES] = bytes(RUN_BYTES)
    set_word(ram, KILLS, 0)
    ram[NIGHT_SPLITS : NIGHT_SPLITS + SPLIT_BYTES] = bytes(SPLIT_BYTES)
    set_word(ram, RNG, word(ram, ENDLESS_SEED) if in_endless(ram) else CAMPAIGN_SEED)
    save_entry(ram)
    cue(ram, INTRO, INTRO_FRAMES)


# No music cue here, so the title theme plays on under the intro.
def roll(ram: bytearray, mode: int, cutscene: Cutscene) -> None:
    ram[MODE], ram[MODE_TIMER], ram[SHOT] = mode, cutscene.shots[0].frames, 0


def title(ram: bytearray, held: int, pressed: int) -> None:
    if ram[MODE_TIMER] == TITLE_CUE:
        signal(ram, MUSIC)
    if pressed & BEGIN:
        set_triple(ram, TIMER, 0)
        roll(ram, STORY, story.INTRO)
    elif pressed & ENDLESS_BUTTON and ram[UNLOCKED]:
        open_endless(ram)
        set_triple(ram, TIMER, 0)
        new_run(ram)


# The run is seeded as the intro ends, so a watched and a skipped intro lead to the same night.
def telling(ram: bytearray, held: int, pressed: int) -> None:
    if pressed & BEGIN or next_shot(ram, MODE_TIMER, SHOT, story.INTRO):
        new_run(ram)


def intro(ram: bytearray, held: int, pressed: int) -> None:
    if not ram[MODE_TIMER]:
        begin_night(ram)


def snuffed(ram: bytearray, held: int, pressed: int) -> None:
    if ram[MODE_TIMER]:
        return
    if in_endless(ram):
        cue(ram, OVER, OVER_RETURN_FRAMES)
        return
    ram[SNUFFS] = min(BYTE, ram[SNUFFS] + 1)
    cue(ram, INTRO, INTRO_FRAMES)


def blast(ram: bytearray) -> None:
    if ram[MODE_TIMER] % BLAST_EVERY:
        return
    x, y = boss_point(ram)
    step = ram[MODE_TIMER] // BLAST_EVERY
    x, y = x + BLAST_DRIFT[step % len(BLAST_DRIFT)], y + BLAST_DRIFT[(step + 3) % len(BLAST_DRIFT)]
    burst(ram, x, y, CINDER if step % 2 else SPARK, BLAST_SPREAD)
    shake(ram, BLAST_SHAKE)
    signal(ram, BREAK)


def clear(ram: bytearray, held: int, pressed: int) -> None:
    blast(ram)
    if ram[MODE_TIMER]:
        return
    ram[NIGHT] += 1
    save_entry(ram)
    cue(ram, INTRO, INTRO_FRAMES)


def defeat(ram: bytearray, held: int, pressed: int) -> None:
    blast(ram)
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


def over(ram: bytearray, held: int, pressed: int) -> None:
    if not ram[MODE_TIMER] and pressed & START:
        close_endless(ram)
        cue(ram, TITLE, 0)


HANDLERS: dict[int, Callable[[bytearray, int, int], None]] = {
    TITLE: title,
    STORY: telling,
    INTRO: intro,
    PLAY: update_play,
    PICK: update_pick,
    SNUFF: snuffed,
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
