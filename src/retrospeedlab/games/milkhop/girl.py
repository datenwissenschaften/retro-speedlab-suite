from retrospeedlab.games.milkhop.codes import BUMP, DOWN, HOP, LEFT, LONG_HOP, NO_MOVE, RIGHT, UP, WET, WINDUP
from retrospeedlab.games.milkhop.effects import signal
from retrospeedlab.games.milkhop.lanes import District
from retrospeedlab.games.milkhop.layout import (
    AIR_FRAMES,
    AIRBORNE,
    BUFFER,
    FACING,
    GIRL_ROW,
    GIRL_X,
    HOP_FROM_ROW,
    HOP_FROM_X,
    HOP_TO_X,
    HOPS,
    LANDING,
    LONG_HOPS,
    WINDUP_DIRECTION,
    WINDUP_LEFT,
)
from retrospeedlab.games.milkhop.traffic import velocity
from retrospeedlab.games.milkhop.tuning import (
    COLUMNS,
    COUNT_LIMIT,
    HOP_FRAMES,
    LANDING_FRAMES,
    LEFT_EDGE,
    LONG_HOP_FRAMES,
    RIGHT_EDGE,
    ROWS,
    SUBPIXELS,
    TILE,
    WINDUP_FRAMES,
)
from retrospeedlab.games.shared.pad import DOWN as DOWN_BIT
from retrospeedlab.games.shared.pad import LEFT as LEFT_BIT
from retrospeedlab.games.shared.pad import RIGHT as RIGHT_BIT
from retrospeedlab.games.shared.pad import UP as UP_BIT
from retrospeedlab.games.shared.pad import A
from retrospeedlab.games.shared.ram import Memory, set_word, signed_word, word

PAD = ((UP_BIT, UP), (DOWN_BIT, DOWN), (LEFT_BIT, LEFT), (RIGHT_BIT, RIGHT))
DELTAS = ((0, -1), (0, 1), (-1, 0), (1, 0))
LONG_FLAG = 0x10
DIRECTION_MASK = 0x0F
TILE_SUBPIXELS = TILE * SUBPIXELS


def direction_of(buttons: int) -> int:
    return next((direction for bit, direction in PAD if buttons & bit), NO_MOVE)


def girl_x(ram: Memory) -> int:
    return signed_word(ram, GIRL_X)


def girl_px(ram: Memory) -> int:
    return girl_x(ram) >> 4


def set_girl_x(ram: bytearray, value: int) -> None:
    set_word(ram, GIRL_X, value)


def place_girl(ram: bytearray, x: int, row: int) -> None:
    set_girl_x(ram, x)
    ram[GIRL_ROW], ram[FACING] = row, UP
    ram[AIRBORNE] = ram[AIR_FRAMES] = ram[WINDUP_LEFT] = ram[LANDING] = 0
    ram[BUFFER] = NO_MOVE


def snapped(x: int) -> int:
    column = max(0, min(COLUMNS - 1, (x + TILE_SUBPIXELS // 2) // TILE_SUBPIXELS))
    return column * TILE_SUBPIXELS


def hop_target(ram: Memory, district: District, direction: int, tiles: int) -> tuple[int, int] | None:
    step_x, step_y = DELTAS[direction]
    row = ram[GIRL_ROW] + step_y * tiles
    if not 0 <= row < ROWS:
        return None
    x = girl_x(ram) if district.lanes[row].kind in WET else snapped(girl_x(ram))
    x += step_x * tiles * TILE_SUBPIXELS
    if step_x and not LEFT_EDGE * SUBPIXELS <= x <= RIGHT_EDGE * SUBPIXELS:
        return None
    return x, row


def launch(ram: bytearray, district: District, direction: int, long: bool) -> None:
    ram[FACING] = direction
    target = hop_target(ram, district, direction, 2 if long else 1)
    if target is None:
        signal(ram, BUMP)
        return
    frames = LONG_HOP_FRAMES if long else HOP_FRAMES
    set_word(ram, HOP_FROM_X, girl_x(ram))
    set_word(ram, HOP_TO_X, target[0])
    ram[HOP_FROM_ROW], ram[GIRL_ROW] = ram[GIRL_ROW], target[1]
    ram[AIRBORNE] = ram[AIR_FRAMES] = frames
    counter = LONG_HOPS if long else HOPS
    set_word(ram, counter, min(COUNT_LIMIT, word(ram, counter) + 1))
    signal(ram, LONG_HOP if long else HOP)


def fly(ram: bytearray) -> None:
    ram[AIRBORNE] -= 1
    start, end = signed_word(ram, HOP_FROM_X), signed_word(ram, HOP_TO_X)
    flown = ram[AIR_FRAMES] - ram[AIRBORNE]
    set_girl_x(ram, start + (end - start) * flown // ram[AIR_FRAMES])
    if not ram[AIRBORNE]:
        ram[LANDING] = LANDING_FRAMES


def wish(ram: bytearray, held: int, pressed: int) -> None:
    if pressed & A:
        direction = direction_of(held)
        ram[BUFFER] = LONG_FLAG | (ram[FACING] if direction == NO_MOVE else direction)
    elif direction_of(pressed) != NO_MOVE:
        ram[BUFFER] = direction_of(pressed)


def act(ram: bytearray, district: District, held: int) -> None:
    action = ram[BUFFER] if ram[BUFFER] != NO_MOVE else direction_of(held)
    ram[BUFFER] = NO_MOVE
    if action == NO_MOVE:
        return
    if action & LONG_FLAG:
        ram[WINDUP_LEFT], ram[WINDUP_DIRECTION] = WINDUP_FRAMES, action & DIRECTION_MASK
        ram[FACING] = action & DIRECTION_MASK
        signal(ram, WINDUP)
        return
    launch(ram, district, action, False)


def update_girl(ram: bytearray, district: District, held: int, pressed: int) -> None:
    wish(ram, held, pressed)
    if ram[AIRBORNE]:
        fly(ram)
        return
    lane = district.lanes[ram[GIRL_ROW]]
    if lane.kind in WET:
        set_girl_x(ram, girl_x(ram) + velocity(ram, lane))
    if ram[WINDUP_LEFT]:
        ram[WINDUP_LEFT] -= 1
        if not ram[WINDUP_LEFT]:
            launch(ram, district, ram[WINDUP_DIRECTION] % len(DELTAS), True)
        return
    if ram[LANDING]:
        ram[LANDING] -= 1
        if ram[LANDING]:
            return
    act(ram, district, held)
