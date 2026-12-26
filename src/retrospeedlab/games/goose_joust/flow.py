from collections.abc import Callable

from retrospeedlab.games.goose_joust import story
from retrospeedlab.games.goose_joust.arenas import ARENAS
from retrospeedlab.games.goose_joust.codes import (
    ARENA_BANNER,
    CLEAR,
    CROWN,
    INTRO,
    KEEP,
    MUSIC,
    OUTRO,
    OVER,
    PLAY,
    QUEEN_BANNER,
    SPLIT_MODES,
    STAR,
    STORY,
    TIMED,
    TITLE,
    TUMBLE,
    WIN,
    WORLD,
)
from retrospeedlab.games.goose_joust.effects import banner, clear_effects, particle, signal, tick_effects
from retrospeedlab.games.goose_joust.eggs import EGG_BASES
from retrospeedlab.games.goose_joust.endless_run import close_endless, next_endless_arena, open_endless
from retrospeedlab.games.goose_joust.forge import EMBER_BASES
from retrospeedlab.games.goose_joust.harm import fall, respawn
from retrospeedlab.games.goose_joust.layout import (
    ARENA,
    ARENA_SPLITS,
    BEST_CHAIN,
    CHAIN,
    CLOCK,
    EGG_SIZE,
    EMBER_SIZE,
    ENDLESS_SEED,
    FRAME,
    HITS_TAKEN,
    LIVES,
    MODE,
    MODE_TIMER,
    RETRIES,
    RNG,
    SCORE,
    SETTLED,
    SHOT,
    SOUND_EVENTS,
    SPAWN_TIMER,
    SPAWNED,
    SPLIT,
    SPLIT_SIZE,
    TIMER,
    TOTAL_EGGS,
    TOTAL_UNSEATED,
    TUMBLES,
    UNLOCKED,
    UNSEATED,
)
from retrospeedlab.games.goose_joust.play import update_play
from retrospeedlab.games.goose_joust.queen import call_queen
from retrospeedlab.games.goose_joust.riders import clear_rivals
from retrospeedlab.games.goose_joust.stage import current_arena, in_endless
from retrospeedlab.games.goose_joust.tuning import (
    INTRO_FRAMES,
    OVER_RETURN_FRAMES,
    START_LIVES,
    TIMER_LIMIT,
    WIN_RETURN_FRAMES,
)
from retrospeedlab.games.shared.cutscene import Cutscene, next_shot
from retrospeedlab.games.shared.endless import ENDLESS_BUTTON
from retrospeedlab.games.shared.lcg import next_random
from retrospeedlab.games.shared.pad import BEGIN, START
from retrospeedlab.games.shared.ram import set_triple, set_word, triple, word

TITLE_SEED = 0x60A5
CAMPAIGN_SEED = 0x1B07
# Rivals flap on frame cadences, so every run starts on the same frame however long the intro played.
CAMPAIGN_FRAME = 1
TITLE_CUE = 1
FIRST_SPAWN = 70
BYTE = 0xFF
SPLIT_BYTES = len(ARENAS) * SPLIT_SIZE
FIREWORK_EVERY = 9
FIREWORK_SPOTS = ((60, 50), (196, 40), (128, 30), (90, 80), (170, 70))


def cue(ram: bytearray, mode: int, frames: int) -> None:
    ram[MODE], ram[MODE_TIMER] = mode, frames
    signal(ram, MUSIC)


def new_run(ram: bytearray) -> None:
    ram[ARENA], ram[LIVES], ram[TUMBLES], ram[RETRIES], ram[BEST_CHAIN] = 0, START_LIVES, 0, 0, 0
    set_triple(ram, SCORE, 0)
    set_triple(ram, TIMER, 0)
    set_word(ram, TOTAL_UNSEATED, 0)
    set_word(ram, TOTAL_EGGS, 0)
    ram[ARENA_SPLITS : ARENA_SPLITS + SPLIT_BYTES] = bytes(SPLIT_BYTES)


def launch(ram: bytearray) -> None:
    set_word(ram, RNG, word(ram, ENDLESS_SEED) if in_endless(ram) else CAMPAIGN_SEED)
    ram[FRAME] = CAMPAIGN_FRAME
    cue(ram, INTRO, INTRO_FRAMES)


# No music cue here, so the title theme plays on under the intro.
def roll(ram: bytearray, mode: int, cutscene: Cutscene) -> None:
    ram[MODE], ram[MODE_TIMER], ram[SHOT] = mode, cutscene.shots[0].frames, 0


def wipe_field(ram: bytearray) -> None:
    clear_rivals(ram)
    for base in EGG_BASES:
        ram[base : base + EGG_SIZE] = bytes(EGG_SIZE)
    for base in EMBER_BASES:
        ram[base : base + EMBER_SIZE] = bytes(EMBER_SIZE)
    clear_effects(ram)


def begin_arena(ram: bytearray) -> None:
    arena = current_arena(ram)
    wipe_field(ram)
    ram[UNSEATED], ram[SETTLED], ram[SPAWNED], ram[CHAIN], ram[HITS_TAKEN] = 0, 0, 0, 0, 0
    ram[SPAWN_TIMER] = FIRST_SPAWN
    set_word(ram, CLOCK, 0)
    set_triple(ram, SPLIT, 0)
    respawn(ram, arena)
    if arena.piece == KEEP:
        call_queen(ram)
        banner(ram, QUEEN_BANNER, 0)
    else:
        banner(ram, ARENA_BANNER, 0)
    ram[MODE] = PLAY


def title(ram: bytearray, held: int, pressed: int) -> None:
    if ram[MODE_TIMER] == TITLE_CUE:
        signal(ram, MUSIC)
    if pressed & BEGIN:
        new_run(ram)
        roll(ram, STORY, story.INTRO)
    elif pressed & ENDLESS_BUTTON and ram[UNLOCKED]:
        open_endless(ram)
        new_run(ram)
        launch(ram)


def telling(ram: bytearray, held: int, pressed: int) -> None:
    if pressed & BEGIN or next_shot(ram, MODE_TIMER, SHOT, story.INTRO):
        launch(ram)


def intro(ram: bytearray, held: int, pressed: int) -> None:
    if not ram[MODE_TIMER]:
        begin_arena(ram)


def tumbling(ram: bytearray, held: int, pressed: int) -> None:
    fall(ram)
    if ram[MODE_TIMER]:
        return
    if ram[LIVES]:
        respawn(ram, current_arena(ram))
        ram[MODE] = PLAY
    elif in_endless(ram):
        cue(ram, OVER, OVER_RETURN_FRAMES)
    else:
        ram[RETRIES] = min(BYTE, ram[RETRIES] + 1)
        ram[LIVES] = START_LIVES
        cue(ram, INTRO, INTRO_FRAMES)


def clear(ram: bytearray, held: int, pressed: int) -> None:
    if ram[MODE_TIMER]:
        return
    if in_endless(ram):
        next_endless_arena(ram)
    else:
        ram[ARENA] += 1
    cue(ram, INTRO, INTRO_FRAMES)


def crown(ram: bytearray, held: int, pressed: int) -> None:
    if ram[MODE_TIMER] % FIREWORK_EVERY == 0:
        x, y = FIREWORK_SPOTS[ram[MODE_TIMER] // FIREWORK_EVERY % len(FIREWORK_SPOTS)]
        particle(ram, x, y, STAR, ram[MODE_TIMER])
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
    TUMBLE: tumbling,
    CLEAR: clear,
    CROWN: crown,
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
