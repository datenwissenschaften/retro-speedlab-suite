from retrospeedlab.games.keytooth.boss import update_boss
from retrospeedlab.games.keytooth.codes import BARS, CLEAR, CLEAR_BANNER, DEFEAT, MUSIC, PLAY, SPIKES
from retrospeedlab.games.keytooth.combat import bite_damage, resolve_bite, touch_foes
from retrospeedlab.games.keytooth.doors import knock_doors, leaving, on_stairs
from retrospeedlab.games.keytooth.effects import banner, signal
from retrospeedlab.games.keytooth.foes import clear_foes, living, update_foes
from retrospeedlab.games.keytooth.harm import hero_point, hurt, shielded
from retrospeedlab.games.keytooth.layout import CLEARED, DEPTH, FLOOR_SPLITS, MODE, MODE_TIMER, ROOM, SPLIT, SPLIT_SIZE
from retrospeedlab.games.keytooth.pickups import collect
from retrospeedlab.games.keytooth.pins import clear_pins, move_pins
from retrospeedlab.games.keytooth.plans import FloorPlan, RoomPlan
from retrospeedlab.games.keytooth.rooms import mark, shift_room
from retrospeedlab.games.keytooth.stage import cleared, floor_plan, in_endless, tile_at
from retrospeedlab.games.keytooth.tine import update_tine
from retrospeedlab.games.keytooth.tuning import CLEAR_FRAMES, DEFEAT_FRAMES, TILE
from retrospeedlab.games.shared.ram import set_triple, triple


def record_split(ram: bytearray) -> None:
    if in_endless(ram):
        return
    set_triple(ram, FLOOR_SPLITS + ram[DEPTH] * SPLIT_SIZE, triple(ram, SPLIT))


def finish(ram: bytearray, mode: int, frames: int) -> None:
    record_split(ram)
    ram[MODE], ram[MODE_TIMER] = mode, frames
    signal(ram, MUSIC)


def spiked(ram: bytearray, plan: FloorPlan, hero: tuple[int, int]) -> None:
    x, y = hero
    if not shielded(ram) and tile_at(ram, plan, x // TILE, y // TILE) == SPIKES:
        hurt(ram, x, y)


def settle_room(ram: bytearray, here: RoomPlan) -> None:
    if here.boss or cleared(ram, ram[ROOM]) or living(ram):
        return
    mark(ram, CLEARED, ram[ROOM])
    if here.trap:
        banner(ram, CLEAR_BANNER, 0)
        signal(ram, BARS)


def fight(ram: bytearray, plan: FloorPlan, here: RoomPlan, hero: tuple[int, int]) -> None:
    update_foes(ram, plan, hero)
    resolve_bite(ram, plan)
    if here.boss and not cleared(ram, ram[ROOM]) and update_boss(ram, plan, bite_damage(ram)):
        mark(ram, CLEARED, ram[ROOM])
        clear_foes(ram)
        clear_pins(ram)
        finish(ram, DEFEAT, DEFEAT_FRAMES)
        return
    move_pins(ram, plan)
    touch_foes(ram)


def update_play(ram: bytearray, held: int, pressed: int) -> None:
    plan = floor_plan(ram)
    here = plan.room(ram[ROOM])
    signal(ram, update_tine(ram, plan, held, pressed))
    knock_doors(ram, plan, held)
    fight(ram, plan, here, hero_point(ram))
    if ram[MODE] != PLAY:
        return
    hero = hero_point(ram)
    spiked(ram, plan, hero)
    if ram[MODE] != PLAY:
        return
    collect(ram, plan, here, hero)
    settle_room(ram, here)
    direction = leaving(hero)
    if on_stairs(here, hero):
        finish(ram, CLEAR, CLEAR_FRAMES)
    elif direction is not None:
        shift_room(ram, plan, direction, hero)
