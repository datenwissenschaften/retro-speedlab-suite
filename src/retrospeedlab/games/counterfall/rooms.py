from retrospeedlab.games.counterfall.boss import wake_boss
from retrospeedlab.games.counterfall.codes import BELL, CHIME, EAST, NORTH, SOUTH, WEST
from retrospeedlab.games.counterfall.cogs import clear_cogs
from retrospeedlab.games.counterfall.effects import burst, signal
from retrospeedlab.games.counterfall.grid import Room, cell_center
from retrospeedlab.games.counterfall.layout import (
    BANNER,
    BELLS_RUNG,
    CHECK_BELL,
    CHECK_GRAVITY,
    CHECK_X,
    CHECK_Y,
    COYOTE,
    FLIP_BUFFER,
    GRAVITY,
    GROUNDED,
    HERO_VX,
    HERO_VY,
    HERO_X,
    HERO_Y,
    ROOM,
    ROOM_CLOCK,
    ROOM_STATE,
    ROOM_STATE_END,
    ROOMS_SEEN,
    SNAPSHOT,
    WEIGHT_PRESENT,
    WEIGHT_SIZE,
    WEIGHT_Y,
    WEIGHTS,
)
from retrospeedlab.games.counterfall.solids import cells, hero_box, hero_pixel
from retrospeedlab.games.counterfall.tuning import (
    BANNER_FRAMES,
    HERO_HEIGHT,
    HERO_WIDTH,
    ROOM_HEIGHT,
    ROOM_WIDTH,
    SUBPIXELS,
)
from retrospeedlab.games.counterfall.world_map import current_room, in_boss_room
from retrospeedlab.games.shared.ram import Memory, set_word, signed_word, word

STATE_SIZE = ROOM_STATE_END - ROOM_STATE
CHIMES = 8


def place_hero(ram: bytearray, x: int, y: int) -> None:
    set_word(ram, HERO_X, x * SUBPIXELS)
    set_word(ram, HERO_Y, y * SUBPIXELS)


def save_checkpoint(ram: bytearray) -> None:
    x, y = hero_pixel(ram)
    set_word(ram, CHECK_X, x)
    set_word(ram, CHECK_Y, y)
    ram[CHECK_GRAVITY] = ram[GRAVITY]
    ram[SNAPSHOT : SNAPSHOT + STATE_SIZE] = ram[ROOM_STATE:ROOM_STATE_END]


def respawn(ram: bytearray) -> None:
    ram[ROOM_STATE:ROOM_STATE_END] = ram[SNAPSHOT : SNAPSHOT + STATE_SIZE]
    clear_cogs(ram)
    place_hero(ram, signed_word(ram, CHECK_X), signed_word(ram, CHECK_Y))
    set_word(ram, HERO_VX, 0)
    set_word(ram, HERO_VY, 0)
    ram[GRAVITY] = ram[CHECK_GRAVITY]
    ram[GROUNDED], ram[COYOTE], ram[FLIP_BUFFER] = 0, 0, 0


def enter_room(ram: bytearray, index: int, x: int, y: int) -> None:
    ram[ROOM] = index
    room = current_room(ram)
    ram[ROOM_STATE:ROOM_STATE_END] = bytes(STATE_SIZE)
    for slot, (_, top) in enumerate(room.ballast):
        base = WEIGHTS + slot * WEIGHT_SIZE
        set_word(ram, base + WEIGHT_Y, top * SUBPIXELS)
        ram[base + WEIGHT_PRESENT] = 1
    place_hero(ram, x, y)
    set_word(ram, ROOM_CLOCK, 0)
    ram[CHECK_BELL] = 0
    set_word(ram, BELLS_RUNG, 0)
    if not word(ram, ROOMS_SEEN) >> index & 1:
        ram[BANNER] = BANNER_FRAMES
    set_word(ram, ROOMS_SEEN, word(ram, ROOMS_SEEN) | 1 << index)
    save_checkpoint(ram)
    if in_boss_room(ram):
        wake_boss(ram)


def ring_bells(ram: bytearray, room: Room) -> None:
    for cell in cells(*hero_box(ram)):
        if cell not in room.bells or ram[CHECK_BELL] == room.bells[cell] + 1:
            continue
        ram[CHECK_BELL] = room.bells[cell] + 1
        set_word(ram, BELLS_RUNG, word(ram, BELLS_RUNG) | 1 << room.bells[cell])
        save_checkpoint(ram)
        signal(ram, BELL)
        burst(ram, cell_center(cell), CHIME, CHIMES, 6)


def edge_crossed(ram: Memory) -> int | None:
    x, y = hero_pixel(ram)
    center_x, center_y = x + HERO_WIDTH // 2, y + HERO_HEIGHT // 2
    if center_x < 0:
        return WEST
    if center_x >= ROOM_WIDTH:
        return EAST
    if center_y < 0:
        return NORTH
    if center_y >= ROOM_HEIGHT:
        return SOUTH
    return None


def arrival(edge: int, x: int, y: int) -> tuple[int, int]:
    if edge == EAST:
        return 1, y
    if edge == WEST:
        return ROOM_WIDTH - HERO_WIDTH - 1, y
    if edge == NORTH:
        return x, ROOM_HEIGHT - HERO_HEIGHT - 1
    return x, 1


def walk_through(ram: bytearray, edge: int, target: int) -> None:
    enter_room(ram, target, *arrival(edge, *hero_pixel(ram)))
