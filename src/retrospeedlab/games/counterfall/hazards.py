import math

from retrospeedlab.games.counterfall.codes import BOLT, DIE, DYING, SPARK, SPIKE_DOWN, SPIKE_LEFT, SPIKE_RIGHT, SPIKE_UP
from retrospeedlab.games.counterfall.effects import burst, shake, signal
from retrospeedlab.games.counterfall.grid import Room
from retrospeedlab.games.counterfall.layout import AREA, AREA_DEATHS, DEATHS, MODE, MODE_TIMER, ROOM_CLOCK
from retrospeedlab.games.counterfall.plans import Saw
from retrospeedlab.games.counterfall.solids import cells, hero_box, overlaps, tile_code
from retrospeedlab.games.counterfall.tuning import COLUMNS, COUNT_LIMIT, DYING_FRAMES, SAW_REACH, TILE
from retrospeedlab.games.shared.ram import Memory, set_word, word

SPIKE_BOXES = {
    SPIKE_UP: (1, 3, 6, 5),
    SPIKE_DOWN: (1, 0, 6, 5),
    SPIKE_RIGHT: (0, 1, 5, 6),
    SPIKE_LEFT: (3, 1, 5, 6),
}
DEATH_SHAKE = 10
DEATH_SPARKS = 10
DEATH_BOLTS = 6
BYTE_LIMIT = 255


def kill(ram: bytearray) -> None:
    if ram[MODE] == DYING:
        return
    ram[MODE], ram[MODE_TIMER] = DYING, DYING_FRAMES
    set_word(ram, DEATHS, min(COUNT_LIMIT, word(ram, DEATHS) + 1))
    ram[AREA_DEATHS + ram[AREA]] = min(BYTE_LIMIT, ram[AREA_DEATHS + ram[AREA]] + 1)
    x, y, width, height = hero_box(ram)
    center = (x + width // 2, y + height // 2)
    burst(ram, center, SPARK, DEATH_SPARKS, 10)
    burst(ram, center, BOLT, DEATH_BOLTS, 6)
    shake(ram, DEATH_SHAKE)
    signal(ram, DIE)


def spiked(ram: Memory, room: Room) -> bool:
    box = hero_box(ram)
    for cell in cells(*box):
        code = tile_code(ram, room, cell)
        if code in SPIKE_BOXES:
            dx, dy, width, height = SPIKE_BOXES[code]
            spike = (cell % COLUMNS * TILE + dx, cell // COLUMNS * TILE + dy, width, height)
            if overlaps(box, spike):
                return True
    return False


def saw_center(saw: Saw, clock: int) -> tuple[int, int]:
    span = (clock + saw.phase) % (2 * saw.period)
    travel = span if span < saw.period else 2 * saw.period - span
    return (
        saw.column * TILE + saw.columns * TILE * travel // saw.period,
        saw.row * TILE + saw.rows * TILE * travel // saw.period,
    )


def touches(ram: Memory, center: tuple[int, int], reach: int) -> bool:
    x, y, width, height = hero_box(ram)
    nearest_x, nearest_y = max(x, min(center[0], x + width - 1)), max(y, min(center[1], y + height - 1))
    return math.hypot(nearest_x - center[0], nearest_y - center[1]) < reach


def sawn(ram: Memory, room: Room) -> bool:
    clock = word(ram, ROOM_CLOCK)
    return any(touches(ram, saw_center(saw, clock), SAW_REACH) for saw in room.saws)


def check_hazards(ram: bytearray, room: Room) -> None:
    if spiked(ram, room) or sawn(ram, room):
        kill(ram)
