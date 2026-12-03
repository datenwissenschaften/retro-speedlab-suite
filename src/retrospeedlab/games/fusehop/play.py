from retrospeedlab.games.fusehop.blast import explode, tick_blasts
from retrospeedlab.games.fusehop.borer import borer_active, move_borer, touching_borer
from retrospeedlab.games.fusehop.codes import (
    DUST,
    FLOOR,
    FUSE_BANNER,
    HURT,
    JARS_BANNER,
    LIFT,
    LOST,
    MORE_JARS,
    PICKUP,
    QUICK_FUSE,
    SPARK,
    SPIKES,
)
from retrospeedlab.games.fusehop.effects import banner, burst, shake, signal
from retrospeedlab.games.fusehop.foes import update_foes
from retrospeedlab.games.fusehop.fuses import tick_jars
from retrospeedlab.games.fusehop.grid import kind, screen_point, set_kind, spikes_up, tile_center
from retrospeedlab.games.fusehop.hero import centered, hero_tile, move_hero
from retrospeedlab.games.fusehop.layout import (
    AIRBORNE,
    CAPACITY,
    CHAMBER_CLOCK,
    DROP_RNG,
    FALLS,
    FUSE,
    HERO_X,
    HERO_Y,
    LIVES,
)
from retrospeedlab.games.fusehop.stage import at_borer, current_chamber
from retrospeedlab.games.fusehop.transitions import borer_down, chamber_done, switch
from retrospeedlab.games.fusehop.tuning import (
    BYTE_LIMIT,
    FUSE_STEP,
    LOST_FRAMES,
    MOST_CAPACITY,
    QUICKEST_FUSE,
    SHAKE_FRAMES,
    SPIKE_PERIOD,
)
from retrospeedlab.games.shared.lcg import next_random
from retrospeedlab.games.shared.ram import set_word, word

CLOCK_WRAP = SPIKE_PERIOD * 2 * 360


def take_pickup(ram: bytearray, tile: int) -> None:
    if kind(ram, tile) == MORE_JARS:
        ram[CAPACITY] = min(MOST_CAPACITY, ram[CAPACITY] + 1)
        banner(ram, JARS_BANNER, ram[CAPACITY])
    else:
        ram[FUSE] = max(QUICKEST_FUSE, ram[FUSE] - FUSE_STEP)
        banner(ram, FUSE_BANNER, ram[FUSE])
    set_kind(ram, tile, FLOOR)
    burst(ram, screen_point(tile_center(tile)), SPARK, 8, 2)
    signal(ram, PICKUP)


def hurt(ram: bytearray) -> None:
    ram[LIVES] = max(0, ram[LIVES] - 1)
    ram[FALLS] = min(BYTE_LIMIT, ram[FALLS] + 1)
    burst(ram, screen_point((ram[HERO_X], ram[HERO_Y])), DUST, 14, 3)
    shake(ram, SHAKE_FRAMES)
    signal(ram, HURT)
    switch(ram, LOST, LOST_FRAMES)


def grounded_checks(ram: bytearray) -> bool:
    if ram[AIRBORNE]:
        return False
    tile = hero_tile(ram)
    if kind(ram, tile) in (MORE_JARS, QUICK_FUSE):
        take_pickup(ram, tile)
    if kind(ram, tile) == LIFT and centered(ram):
        chamber_done(ram)
        return True
    if kind(ram, tile) == SPIKES and spikes_up(ram):
        hurt(ram)
        return True
    return False


def update_play(ram: bytearray, held: int, pressed: int) -> None:
    set_word(ram, CHAMBER_CLOCK, (word(ram, CHAMBER_CLOCK) + 1) % CLOCK_WRAP)
    next_random(ram, DROP_RNG)
    move_hero(ram, held, pressed)
    if grounded_checks(ram):
        return
    tick_blasts(ram)
    for slot in tick_jars(ram):
        explode(ram, slot)
    if at_borer(ram):
        if borer_active(ram):
            move_borer(ram, current_chamber(ram))
        if not borer_active(ram):
            borer_down(ram)
            return
    if update_foes(ram) or touching_borer(ram):
        hurt(ram)
