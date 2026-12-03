from retrospeedlab.games.keytooth.body import place
from retrospeedlab.games.keytooth.boss import spawn_boss
from retrospeedlab.games.keytooth.codes import EAST, FLOOR_BANNER, GILT, NORTH, PLAY, SHIFT, WEST
from retrospeedlab.games.keytooth.effects import banner
from retrospeedlab.games.keytooth.foes import clear_foes, spawn
from retrospeedlab.games.keytooth.layout import (
    ALTAR_USED,
    CLEARED,
    ENTRY_RELICS,
    ENTRY_TEETH,
    FACING,
    GUARDED,
    HERO_X,
    MODE,
    MODE_TIMER,
    OPENED,
    PREVIOUS_ROOM,
    RELICS,
    ROOM,
    SHIFT_EDGE,
    SPLIT,
    TAKEN,
    TEETH,
    VISITED,
    WAX_USED,
)
from retrospeedlab.games.keytooth.pickups import clear_loose
from retrospeedlab.games.keytooth.pins import clear_pins
from retrospeedlab.games.keytooth.plans import FloorPlan, neighbor
from retrospeedlab.games.keytooth.stage import cleared, floor_plan
from retrospeedlab.games.keytooth.tine import hero_body, owns
from retrospeedlab.games.keytooth.tuning import SHIFT_FRAMES, TILE
from retrospeedlab.games.shared.ram import set_triple, set_word, word

HERO_BYTES = 0x14
FACING_DOWN = 2
HALF_TILE = TILE // 2
NEAR_EDGE, FAR_EDGE = TILE + HALF_TILE, 14 * TILE + HALF_TILE
FAR_ROW = 11 * TILE + HALF_TILE


def mark(ram: bytearray, address: int, index: int) -> None:
    set_word(ram, address, word(ram, address) | 1 << index)


def enter_room(ram: bytearray, plan: FloorPlan, index: int) -> None:
    ram[ROOM] = index
    mark(ram, VISITED, index)
    clear_foes(ram)
    clear_pins(ram)
    clear_loose(ram)
    ram[GUARDED] = int(owns(ram, GILT))
    here = plan.room(index)
    if cleared(ram, index):
        return
    if here.boss:
        spawn_boss(ram, plan)
        return
    if not here.foes:
        mark(ram, CLEARED, index)
    for spot in here.foes:
        spawn(ram, plan, spot)


def begin_floor(ram: bytearray) -> None:
    plan = floor_plan(ram)
    for address in (VISITED, CLEARED, TAKEN):
        set_word(ram, address, 0)
    set_triple(ram, OPENED, 0)
    set_triple(ram, SPLIT, 0)
    ram[ALTAR_USED], ram[WAX_USED], ram[ENTRY_TEETH], ram[ENTRY_RELICS] = 0, 0, ram[TEETH], ram[RELICS]
    ram[HERO_X : HERO_X + HERO_BYTES] = bytes(HERO_BYTES)
    ram[FACING] = FACING_DOWN
    column, row = plan.entry
    place(ram, hero_body(ram, plan), column * TILE + HALF_TILE, row * TILE + HALF_TILE)
    enter_room(ram, plan, plan.start)
    ram[MODE], ram[MODE_TIMER] = PLAY, 0
    banner(ram, FLOOR_BANNER, 0)


def arrival(direction: int, x: int, y: int) -> tuple[int, int]:
    if direction == EAST:
        return NEAR_EDGE, y
    if direction == WEST:
        return FAR_EDGE, y
    if direction == NORTH:
        return x, FAR_ROW
    return x, NEAR_EDGE


def shift_room(ram: bytearray, plan: FloorPlan, direction: int, hero: tuple[int, int]) -> None:
    target = neighbor(ram[ROOM], direction)
    if target is None:
        raise ValueError(f"Room {ram[ROOM]} has no room towards {direction}")
    ram[PREVIOUS_ROOM], ram[SHIFT_EDGE] = ram[ROOM], direction
    enter_room(ram, plan, target)
    place(ram, hero_body(ram, plan), *arrival(direction, *hero))
    ram[MODE], ram[MODE_TIMER] = SHIFT, SHIFT_FRAMES
