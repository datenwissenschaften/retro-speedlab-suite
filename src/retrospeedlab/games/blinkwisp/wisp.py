from dataclasses import dataclass

from retrospeedlab.games.blinkwisp.blueprint import Room
from retrospeedlab.games.blinkwisp.codes import BOUNCE, BRAZIER, CRYSTAL, FIZZLE, GLINT, POOF, SLASH, TIMBER
from retrospeedlab.games.blinkwisp.effects import signal, spark
from retrospeedlab.games.blinkwisp.fixtures import flip, light, scorch
from retrospeedlab.games.blinkwisp.grid import MIRRORS, WISP_SOLID, cell_at, cell_code, on_screen, wisp_tile
from retrospeedlab.games.blinkwisp.layout import (
    TRAIL,
    TRAIL_NEXT,
    TRAIL_POINTS,
    WISP_BOUNCES,
    WISP_COOLDOWN,
    WISP_DX,
    WISP_DY,
    WISP_FIRE,
    WISP_FLYING,
    WISP_LIFE,
    WISP_MIRROR,
    WISP_X,
    WISP_Y,
)
from retrospeedlab.games.blinkwisp.tuning import (
    COLUMNS,
    DIAGONAL_SPEED,
    STRAIGHT_SPEED,
    TILE,
    WISP_HALF,
    WISP_MAX_BOUNCES,
)
from retrospeedlab.games.blinkwisp.tuning import WISP_COOLDOWN as COOLDOWN_FRAMES
from retrospeedlab.games.shared.ram import Memory, set_word, signed_byte, word

NO_MIRROR = 0xFF
TRAIL_EVERY = 2
BYTE_LIMIT = 0xFF
EDGE = TILE - 1


def wisp_center(ram: Memory) -> tuple[int, int]:
    return word(ram, WISP_X), word(ram, WISP_Y)


def heading(ram: Memory) -> tuple[int, int]:
    return signed_byte(ram, WISP_DX), signed_byte(ram, WISP_DY)


def set_heading(ram: bytearray, dx: int, dy: int) -> None:
    ram[WISP_DX], ram[WISP_DY] = dx & 0xFF, dy & 0xFF


def stow(ram: bytearray) -> None:
    ram[WISP_FLYING], ram[WISP_FIRE] = 0, 0


def mark_trail(ram: bytearray, x: int, y: int) -> None:
    slot = ram[TRAIL_NEXT]
    ram[TRAIL + slot * 2], ram[TRAIL + slot * 2 + 1] = min(BYTE_LIMIT, x), min(BYTE_LIMIT, y)
    ram[TRAIL_NEXT] = (slot + 1) % TRAIL_POINTS


def reset_trail(ram: bytearray, x: int, y: int) -> None:
    for _ in range(TRAIL_POINTS):
        mark_trail(ram, x, y)


def trail(ram: Memory) -> list[tuple[int, int]]:
    first = ram[TRAIL_NEXT]
    slots = [(first + index) % TRAIL_POINTS for index in range(TRAIL_POINTS)]
    return [(ram[TRAIL + slot * 2], ram[TRAIL + slot * 2 + 1]) for slot in slots]


def fizzle(ram: bytearray) -> None:
    spark(ram, *wisp_center(ram), POOF)
    stow(ram)
    ram[WISP_COOLDOWN] = COOLDOWN_FRAMES
    signal(ram, FIZZLE)


@dataclass(slots=True, frozen=True)
class Contact:
    codes: dict[int, int]
    edge: bool

    def touches(self) -> bool:
        return self.edge or bool(self.codes)


def box_corners(x: int, y: int) -> tuple[tuple[int, int], ...]:
    near, far = WISP_HALF, WISP_HALF - 1
    return ((x - near, y - near), (x + far, y - near), (x - near, y + far), (x + far, y + far))


def contact(ram: Memory, room: Room, x: int, y: int) -> Contact:
    corners = box_corners(x, y)
    cells = {cell_at(px, py) for px, py in corners if on_screen(px, py)}
    codes = {cell: cell_code(ram, room, cell) for cell in cells}
    solid = {cell: code for cell, code in codes.items() if code in WISP_SOLID}
    return Contact(solid, not all(on_screen(px, py) for px, py in corners))


def strike(ram: bytearray, room: Room, hit: Contact) -> bool:
    if ram[WISP_FIRE] and not hit.edge and all(code == TIMBER for code in hit.codes.values()):
        for cell in sorted(hit.codes):
            scorch(ram, room, cell)
        return False
    for cell, code in sorted(hit.codes.items()):
        if code == BRAZIER:
            light(ram, room, cell)
            ram[WISP_FIRE] = 1
        elif code == CRYSTAL:
            flip(ram, cell)
    ram[WISP_BOUNCES] += 1
    signal(ram, BOUNCE)
    return True


def side(code: int, x: int, y: int, cell: int) -> int:
    local_x, local_y = x - cell % COLUMNS * TILE, y - cell // COLUMNS * TILE
    value = local_x + local_y - EDGE if code == SLASH else local_x - local_y
    return (value > 0) - (value < 0)


def mirror(ram: bytearray, room: Room, before: tuple[int, int], after: tuple[int, int]) -> None:
    code = wisp_tile(ram, room, *after)
    if code not in MIRRORS:
        ram[WISP_MIRROR] = NO_MIRROR
        return
    cell = cell_at(*after)
    if cell == ram[WISP_MIRROR]:
        return
    was, now = side(code, *before, cell), side(code, *after, cell)
    if now and was * now >= 0:
        return
    dx, dy = heading(ram)
    set_heading(ram, *((-dy, -dx) if code == SLASH else (dy, dx)))
    ram[WISP_MIRROR] = cell
    spark(ram, *after, GLINT)
    signal(ram, BOUNCE)


def nudge_axis(ram: bytearray, room: Room, x: int, y: int, horizontal: bool) -> tuple[int, int]:
    dx, dy = heading(ram)
    delta = dx if horizontal else dy
    if not delta:
        return x, y
    moved = (x + delta, y) if horizontal else (x, y + delta)
    hit = contact(ram, room, *moved)
    if not hit.touches() or not strike(ram, room, hit):
        return moved
    set_heading(ram, -dx if horizontal else dx, dy if horizontal else -dy)
    return x, y


def advance(ram: bytearray, room: Room) -> None:
    before = wisp_center(ram)
    x, y = nudge_axis(ram, room, *before, True)
    x, y = nudge_axis(ram, room, x, y, False)
    set_word(ram, WISP_X, x)
    set_word(ram, WISP_Y, y)
    mirror(ram, room, before, (x, y))


def update_wisp(ram: bytearray, room: Room) -> None:
    if not ram[WISP_FLYING]:
        ram[WISP_COOLDOWN] = max(0, ram[WISP_COOLDOWN] - 1)
        return
    ram[WISP_LIFE] -= 1
    dx, dy = heading(ram)
    for _ in range(STRAIGHT_SPEED if not dx or not dy else DIAGONAL_SPEED):
        advance(ram, room)
        if ram[WISP_BOUNCES] > WISP_MAX_BOUNCES:
            break
    if ram[WISP_LIFE] % TRAIL_EVERY == 0:
        mark_trail(ram, *wisp_center(ram))
    if not ram[WISP_LIFE] or ram[WISP_BOUNCES] > WISP_MAX_BOUNCES:
        fizzle(ram)
