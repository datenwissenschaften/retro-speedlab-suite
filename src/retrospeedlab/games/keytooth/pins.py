from retrospeedlab.games.keytooth.body import DIRECTIONS
from retrospeedlab.games.keytooth.codes import GLINT, PIN, SOLID
from retrospeedlab.games.keytooth.effects import signal, spark
from retrospeedlab.games.keytooth.harm import hero_point, hurt, shielded
from retrospeedlab.games.keytooth.layout import FRAME, PIN_DX, PIN_DY, PIN_LIFE, PIN_SIZE, PIN_SLOTS, PIN_X, PIN_Y, PINS
from retrospeedlab.games.keytooth.plans import FloorPlan
from retrospeedlab.games.keytooth.stage import tile_at
from retrospeedlab.games.keytooth.tuning import HERO_HALF, PIN_REACH, ROOM_HEIGHT, ROOM_WIDTH, TILE
from retrospeedlab.games.shared.ram import Memory, signed_byte

PIN_LIFE_FRAMES = 150
STRAIGHT_STEP = 2
BYTE = 0xFF
PINS_END = PINS + PIN_SLOTS * PIN_SIZE


def pin_bases() -> range:
    return range(PINS, PINS_END, PIN_SIZE)


def fire(ram: bytearray, x: int, y: int, direction: int) -> None:
    base = next((base for base in pin_bases() if not ram[base + PIN_LIFE]), None)
    if base is None:
        return
    dx, dy = DIRECTIONS[direction]
    ram[base + PIN_LIFE] = PIN_LIFE_FRAMES
    ram[base + PIN_X], ram[base + PIN_Y] = x & BYTE, y & BYTE
    ram[base + PIN_DX], ram[base + PIN_DY] = dx & BYTE, dy & BYTE
    signal(ram, PIN)


def clear_pins(ram: bytearray) -> None:
    ram[PINS:PINS_END] = bytes(PINS_END - PINS)


def pin_point(ram: Memory, base: int) -> tuple[int, int]:
    return ram[base + PIN_X], ram[base + PIN_Y]


def snap_pin(ram: bytearray, base: int) -> None:
    spark(ram, *pin_point(ram, base), GLINT, 0)
    ram[base + PIN_LIFE] = 0


def pin_step(ram: Memory, base: int) -> tuple[int, int]:
    dx, dy = signed_byte(ram, base + PIN_DX), signed_byte(ram, base + PIN_DY)
    if dx and dy:
        reach = 1 + (ram[FRAME] & 1)
        return dx * reach, dy * reach
    return dx * STRAIGHT_STEP, dy * STRAIGHT_STEP


def move_pin(ram: bytearray, plan: FloorPlan, base: int, hero: tuple[int, int]) -> None:
    ram[base + PIN_LIFE] -= 1
    dx, dy = pin_step(ram, base)
    x, y = ram[base + PIN_X] + dx, ram[base + PIN_Y] + dy
    inside = 0 <= x < ROOM_WIDTH and 0 <= y < ROOM_HEIGHT
    if not inside or tile_at(ram, plan, x // TILE, y // TILE) in SOLID:
        snap_pin(ram, base)
        return
    ram[base + PIN_X], ram[base + PIN_Y] = x, y
    near = abs(x - hero[0]) < PIN_REACH + HERO_HALF and abs(y - hero[1]) < PIN_REACH + HERO_HALF
    if near and not shielded(ram):
        ram[base + PIN_LIFE] = 0
        hurt(ram, x - dx * TILE, y - dy * TILE)


def move_pins(ram: bytearray, plan: FloorPlan) -> None:
    hero = hero_point(ram)
    for base in pin_bases():
        if ram[base + PIN_LIFE]:
            move_pin(ram, plan, base, hero)
