from retrospeedlab.games.deepset.body import hero_pixel
from retrospeedlab.games.deepset.boss import update_boss
from retrospeedlab.games.deepset.codes import CLEAR, FINALE, JINGLE, MUSIC, PLAY
from retrospeedlab.games.deepset.depths import current_depth, in_nest
from retrospeedlab.games.deepset.effects import signal
from retrospeedlab.games.deepset.foes import update_foes
from retrospeedlab.games.deepset.harm import check_hazards
from retrospeedlab.games.deepset.hero import update_hero
from retrospeedlab.games.deepset.lanterns import light_lanterns
from retrospeedlab.games.deepset.layout import (
    BOSS_HP,
    DEPTH,
    DEPTH_CLOCK,
    DEPTH_SPLITS,
    MODE,
    MODE_TIMER,
    SPLIT,
    SPLIT_SIZE,
)
from retrospeedlab.games.deepset.mortar import update_globs
from retrospeedlab.games.deepset.pellets import update_pellets
from retrospeedlab.games.deepset.tuning import CLEAR_FRAMES, COUNT_LIMIT, FINALE_FRAMES
from retrospeedlab.games.shared.ram import set_triple, set_word, triple, word


def record_split(ram: bytearray) -> None:
    set_triple(ram, DEPTH_SPLITS + ram[DEPTH] * SPLIT_SIZE, triple(ram, SPLIT))


def clear_depth(ram: bytearray) -> None:
    record_split(ram)
    ram[MODE], ram[MODE_TIMER] = CLEAR, CLEAR_FRAMES
    signal(ram, JINGLE)


def fell_the_queen(ram: bytearray) -> None:
    record_split(ram)
    ram[MODE], ram[MODE_TIMER] = FINALE, FINALE_FRAMES
    signal(ram, MUSIC)


def update_play(ram: bytearray, held: int, pressed: int) -> None:
    depth = current_depth(ram)
    set_word(ram, DEPTH_CLOCK, min(COUNT_LIMIT, word(ram, DEPTH_CLOCK) + 1))
    update_hero(ram, depth, held, pressed)
    update_globs(ram, depth)
    update_foes(ram, depth)
    update_pellets(ram, depth)
    if in_nest(ram):
        update_boss(ram, depth)
        if not ram[BOSS_HP] and ram[MODE] == PLAY:
            fell_the_queen(ram)
    if ram[MODE] != PLAY:
        return
    check_hazards(ram, depth)
    if ram[MODE] != PLAY:
        return
    light_lanterns(ram, depth)
    if not in_nest(ram) and hero_pixel(ram)[1] >= depth.height:
        clear_depth(ram)
