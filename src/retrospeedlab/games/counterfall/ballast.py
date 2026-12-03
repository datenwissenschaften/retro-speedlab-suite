from retrospeedlab.games.counterfall.boss import strike, strikes
from retrospeedlab.games.counterfall.codes import (
    DUST,
    GATE,
    GATE_OPENS,
    GLASS,
    PLATE,
    PLATE_CLICK,
    SHARD,
    SHATTER,
    SLAM,
    SPARK,
)
from retrospeedlab.games.counterfall.effects import burst, shake, signal, spray
from retrospeedlab.games.counterfall.grid import Room, cell_center
from retrospeedlab.games.counterfall.hazards import kill
from retrospeedlab.games.counterfall.hero import clamp, pull
from retrospeedlab.games.counterfall.layout import (
    GATE_OPEN,
    GLASS_BROKEN,
    PLATES,
    WEIGHT_PRESENT,
    WEIGHT_SIZE,
    WEIGHT_VY,
    WEIGHT_Y,
    WEIGHTS,
)
from retrospeedlab.games.counterfall.solids import (
    ballast_boxes,
    ballast_tiles_blocked,
    cells,
    hero_box,
    overlaps,
    tile_code,
)
from retrospeedlab.games.counterfall.tuning import (
    BALLAST,
    BALLAST_GRAVITY,
    BALLAST_TERMINAL,
    GLASS_BREAK_SPEED,
    ROOM_HEIGHT,
    SLAM_SPEED,
    SUBPIXELS,
)
from retrospeedlab.games.shared.ram import set_word, signed_word

SLAM_SHAKE = 6
GLASS_SHAKE = 4
GATE_SHAKE = 12
SLAM_DUST = 6
SHARDS = 5
HALF = BALLAST // 2


def break_glass(ram: bytearray, room: Room, left: int, top: int) -> None:
    for cell in cells(left, top, BALLAST, BALLAST):
        if tile_code(ram, room, cell) != GLASS:
            continue
        index = room.glass[cell]
        ram[GLASS_BROKEN + index // 8] |= 1 << index % 8
        burst(ram, cell_center(cell), SHARD, SHARDS, 8)
        signal(ram, SHATTER)
        shake(ram, GLASS_SHAKE)


def crushes(ram: bytearray, left: int, top: int) -> bool:
    return overlaps((left, top, BALLAST, BALLAST), hero_box(ram))


def blocked(ram: bytearray, room: Room, slot: int, left: int, top: int, speed: int) -> bool:
    box = (left, top, BALLAST, BALLAST)
    if any(overlaps(box, other) for other in ballast_boxes(ram, room, slot)):
        return True
    if abs(speed) >= GLASS_BREAK_SPEED:
        break_glass(ram, room, left, top)
    return ballast_tiles_blocked(ram, room, left, top)


def press_plates(ram: bytearray, room: Room, left: int, face: int) -> None:
    for cell in cells(left, face, BALLAST, 1):
        if room.tiles[cell] != PLATE:
            continue
        bit = 1 << room.plates[cell]
        if not ram[PLATES] & bit:
            ram[PLATES] |= bit
            signal(ram, PLATE_CLICK)
            burst(ram, (cell_center(cell)[0], face), SPARK, 4, 6)


def slam(ram: bytearray, left: int, top: int, speed: int) -> None:
    if abs(speed) < SLAM_SPEED:
        return
    signal(ram, SLAM)
    shake(ram, SLAM_SHAKE)
    face = top + BALLAST if speed > 0 else top
    spray(ram, (left + HALF, face), DUST, SLAM_DUST, (0, -pull(ram) * 3))


def drop(ram: bytearray, room: Room, slot: int, left: int) -> None:
    base = WEIGHTS + slot * WEIGHT_SIZE
    speed = clamp(signed_word(ram, base + WEIGHT_VY) + pull(ram) * BALLAST_GRAVITY, BALLAST_TERMINAL)
    position = signed_word(ram, base + WEIGHT_Y)
    pixel, goal, step = position // SUBPIXELS, (position + speed) // SUBPIXELS, 1 if speed > 0 else -1
    while pixel != goal:
        if strikes(ram, left, pixel + step):
            strike(ram, slot, left, pixel + step)
            return
        if crushes(ram, left, pixel + step):
            kill(ram)
        if blocked(ram, room, slot, left, pixel + step, speed):
            set_word(ram, base + WEIGHT_Y, pixel * SUBPIXELS + (SUBPIXELS - 1 if step > 0 else 0))
            set_word(ram, base + WEIGHT_VY, 0)
            slam(ram, left, pixel, speed)
            press_plates(ram, room, left, pixel + BALLAST if step > 0 else pixel - 1)
            return
        pixel += step
    set_word(ram, base + WEIGHT_Y, position + speed)
    set_word(ram, base + WEIGHT_VY, speed)
    if pixel >= ROOM_HEIGHT or pixel <= -BALLAST:
        ram[base + WEIGHT_PRESENT] = 0


def open_gate(ram: bytearray, room: Room) -> None:
    if ram[GATE_OPEN] or not room.plates or ram[PLATES] != (1 << len(room.plates)) - 1:
        return
    ram[GATE_OPEN] = 1
    signal(ram, GATE_OPENS)
    shake(ram, GATE_SHAKE)
    for cell, code in enumerate(room.tiles):
        if code == GATE:
            burst(ram, cell_center(cell), SPARK, 2, 8)


def update_ballast(ram: bytearray, room: Room) -> None:
    for slot, (left, _) in enumerate(room.ballast):
        if ram[WEIGHTS + slot * WEIGHT_SIZE + WEIGHT_PRESENT]:
            drop(ram, room, slot, left)
    open_gate(ram, room)
