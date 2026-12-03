from retrospeedlab.games.shared.ram import set_triple, triple, word
from retrospeedlab.games.sumspire.codes import KING_GAIN, KING_GULP, MINION
from retrospeedlab.games.sumspire.effects import popup, signal, swallow
from retrospeedlab.games.sumspire.feast import power_of
from retrospeedlab.games.sumspire.floors import Floor
from retrospeedlab.games.sumspire.foes import foe_bases, foe_value, living, place_foe, step_x
from retrospeedlab.games.sumspire.layout import (
    FOE_DIRECTION,
    FOE_KIND,
    FOE_VY,
    FOE_X,
    FOE_Y,
    KING_FLASH,
    KING_VALUE,
    SPAWN_SIDE,
    SPAWN_TIMER,
)
from retrospeedlab.games.sumspire.terrain import floored, walled
from retrospeedlab.games.sumspire.tuning import POWER_LIMIT, TILE

SPAWN_EVERY = 80
MINION_STEP = 0xA0
MINION_GRAVITY = 3
MINION_MAX_FALL = 64
SUB_SHIFT = 4
SIGNIFICANT = 100
SHARE = 4
KING_FLASH_FRAMES = 12


def rounded(value: int) -> int:
    scale = 1
    while value >= SIGNIFICANT * scale:
        scale *= 10
    return max(1, value // scale * scale)


def spawn_minion(ram: bytearray, floor: Floor) -> None:
    free = [base for base in foe_bases() if not ram[base + FOE_KIND]]
    if not free or not floor.spawns:
        return
    column, row = floor.spawns[ram[SPAWN_SIDE] % len(floor.spawns)]
    ram[SPAWN_SIDE] = (ram[SPAWN_SIDE] + 1) % len(floor.spawns)
    place_foe(ram, free[0], MINION, column * TILE, row * TILE, rounded(power_of(ram) // SHARE))


def minion_fall(ram: bytearray, base: int) -> None:
    velocity = min(MINION_MAX_FALL, ram[base + FOE_VY] + MINION_GRAVITY)
    ram[base + FOE_VY] = velocity
    ram[base + FOE_Y] += velocity >> SUB_SHIFT


def march(ram: bytearray, floor: Floor, base: int, target_x: int) -> None:
    x, y = word(ram, base + FOE_X), ram[base + FOE_Y]
    if not floored(ram, floor, x + TILE // 2, y + TILE):
        minion_fall(ram, base)
        return
    ram[base + FOE_Y], ram[base + FOE_VY] = (y + TILE) // TILE * TILE - TILE, 0
    ram[base + FOE_DIRECTION] = int(target_x > x + TILE // 2)
    ahead = x + TILE if ram[base + FOE_DIRECTION] else x - 1
    if not walled(ram, floor, ahead, y + TILE // 2):
        step_x(ram, base, MINION_STEP)


def update_minions(ram: bytearray, floor: Floor, king_center: int) -> None:
    ram[SPAWN_TIMER] = max(0, ram[SPAWN_TIMER] - 1)
    if not ram[SPAWN_TIMER]:
        ram[SPAWN_TIMER] = SPAWN_EVERY
        spawn_minion(ram, floor)
    for base in living(ram):
        if ram[base + FOE_KIND] == MINION:
            march(ram, floor, base, king_center)


def feed_king(ram: bytearray, base: int, x: int, y: int) -> None:
    value = foe_value(ram, base)
    ram[base + FOE_KIND] = 0
    set_triple(ram, KING_VALUE, min(POWER_LIMIT, triple(ram, KING_VALUE) + value))
    swallow(ram, word(ram, base + FOE_X), ram[base + FOE_Y], MINION)
    popup(ram, x, y, value, KING_GAIN)
    ram[KING_FLASH] = KING_FLASH_FRAMES
    signal(ram, KING_GULP)
