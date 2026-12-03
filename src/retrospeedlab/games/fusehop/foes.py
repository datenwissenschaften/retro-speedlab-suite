from retrospeedlab.games.fusehop.codes import (
    CRAWLER,
    DARTER,
    DOWN,
    LANDING,
    LEFT,
    LEFT_TURN,
    LIFT,
    NO_FOE,
    OPPOSITE,
    RIGHT,
    RIGHT_TURN,
    STEPS,
    UP,
)
from retrospeedlab.games.fusehop.grid import kind, neighbor, tile_center, tile_of
from retrospeedlab.games.fusehop.jars import jar_at
from retrospeedlab.games.fusehop.layout import (
    AIRBORNE,
    FOE_DIRECTION,
    FOE_KIND,
    FOE_SIZE,
    FOE_X,
    FOE_Y,
    FOES,
    HERO_X,
    HERO_Y,
)
from retrospeedlab.games.fusehop.tuning import CATCH_RANGE, CRAWLER_SPEED, DARTER_SPEED, FOE_SLOTS, HALF_TILE, TILE
from retrospeedlab.games.shared.ram import Memory

SLOTS = tuple(FOES + slot * FOE_SIZE for slot in range(FOE_SLOTS))
SPEEDS = {CRAWLER: CRAWLER_SPEED, DARTER: DARTER_SPEED}
TURNS = {CRAWLER: RIGHT_TURN, DARTER: LEFT_TURN}
FIRST_HEADINGS = (RIGHT, DOWN, LEFT, UP)


def foe_walkable(ram: Memory, tile: int | None) -> bool:
    return tile is not None and kind(ram, tile) in LANDING and kind(ram, tile) != LIFT and jar_at(ram, tile) is None


def spawn_foes(ram: bytearray, spawns: list[tuple[int, int]]) -> None:
    ram[FOES : FOES + FOE_SLOTS * FOE_SIZE] = bytes(FOE_SLOTS * FOE_SIZE)
    for slot, (foe, tile) in zip(SLOTS, spawns):
        ram[slot + FOE_KIND] = foe
        ram[slot + FOE_X], ram[slot + FOE_Y] = tile_center(tile)
        open_ways = [way for way in FIRST_HEADINGS if foe_walkable(ram, neighbor(tile, way))]
        ram[slot + FOE_DIRECTION] = open_ways[0] if open_ways else RIGHT


def foe_tile(ram: Memory, slot: int) -> int:
    return tile_of(ram[slot + FOE_X], ram[slot + FOE_Y])


def alive(ram: Memory, slot: int) -> bool:
    return ram[slot + FOE_KIND] in SPEEDS


def choose_way(ram: bytearray, slot: int) -> bool:
    tile, heading = foe_tile(ram, slot), ram[slot + FOE_DIRECTION] % len(STEPS)
    turn = TURNS[ram[slot + FOE_KIND]]
    for way in (heading, turn[heading], OPPOSITE[turn[heading]], OPPOSITE[heading]):
        if foe_walkable(ram, neighbor(tile, way)):
            ram[slot + FOE_DIRECTION] = way
            return True
    return False


def crawl(ram: bytearray, slot: int) -> None:
    for _ in range(SPEEDS[ram[slot + FOE_KIND]]):
        centered = ram[slot + FOE_X] % TILE == HALF_TILE and ram[slot + FOE_Y] % TILE == HALF_TILE
        if centered and not choose_way(ram, slot):
            return
        step_x, step_y = STEPS[ram[slot + FOE_DIRECTION] % len(STEPS)]
        ram[slot + FOE_X] += step_x
        ram[slot + FOE_Y] += step_y


def touching(ram: Memory, slot: int) -> bool:
    return max(abs(ram[slot + FOE_X] - ram[HERO_X]), abs(ram[slot + FOE_Y] - ram[HERO_Y])) < CATCH_RANGE


def update_foes(ram: bytearray) -> bool:
    caught = False
    for slot in SLOTS:
        if not alive(ram, slot):
            continue
        crawl(ram, slot)
        caught = caught or (not ram[AIRBORNE] and touching(ram, slot))
    return caught


def foes_on(ram: Memory, tiles: set[int]) -> list[int]:
    return [slot for slot in SLOTS if alive(ram, slot) and foe_tile(ram, slot) in tiles]


def remove_foe(ram: bytearray, slot: int) -> None:
    ram[slot + FOE_KIND] = NO_FOE
