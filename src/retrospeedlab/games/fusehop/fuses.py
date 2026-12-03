from retrospeedlab.games.fusehop.borer import borer_active, borer_tiles
from retrospeedlab.games.fusehop.codes import LANDING, LIT_JAR, SLIDING_JAR, STEPS
from retrospeedlab.games.fusehop.foes import foes_on
from retrospeedlab.games.fusehop.grid import kind, neighbor
from retrospeedlab.games.fusehop.hero import hero_tile
from retrospeedlab.games.fusehop.jars import jar_at, live_slots
from retrospeedlab.games.fusehop.layout import AIRBORNE, JAR_DIRECTION, JAR_FUSE, JAR_OFFSET, JAR_STATE, JAR_TILE
from retrospeedlab.games.fusehop.tuning import JAR_SLIDE_SPEED, TILE
from retrospeedlab.games.shared.ram import Memory


def slide_open(ram: Memory, tile: int | None) -> bool:
    if tile is None or kind(ram, tile) not in LANDING or jar_at(ram, tile) is not None:
        return False
    return ram[AIRBORNE] > 0 or tile != hero_tile(ram)


def bumps(ram: Memory, tiles: set[int]) -> bool:
    return bool(foes_on(ram, tiles)) or borer_active(ram) and bool(borer_tiles(ram) & tiles)


def slide(ram: bytearray, slot: int) -> bool:
    tile, direction = ram[slot + JAR_TILE], ram[slot + JAR_DIRECTION] % len(STEPS)
    ahead = neighbor(tile, direction)
    if ram[slot + JAR_OFFSET] == 0:
        if ahead is not None and bumps(ram, {ahead}):
            return True
        if not slide_open(ram, ahead):
            ram[slot + JAR_STATE] = LIT_JAR
            return False
    ram[slot + JAR_OFFSET] += JAR_SLIDE_SPEED
    if ram[slot + JAR_OFFSET] >= TILE and ahead is not None:
        ram[slot + JAR_TILE], ram[slot + JAR_OFFSET] = ahead, 0
    return False


def tick_jars(ram: bytearray) -> list[int]:
    bursting: list[int] = []
    for slot in live_slots(ram):
        bumped = slide(ram, slot) if ram[slot + JAR_STATE] == SLIDING_JAR else False
        ram[slot + JAR_FUSE] = max(0, ram[slot + JAR_FUSE] - 1)
        if bumped or not ram[slot + JAR_FUSE] or bumps(ram, {ram[slot + JAR_TILE]}):
            bursting.append(slot)
    return bursting
