from retrospeedlab.games.cinderhook.codes import SPLASH
from retrospeedlab.games.cinderhook.effects import spray
from retrospeedlab.games.cinderhook.hazards import hero_box, overlaps
from retrospeedlab.games.cinderhook.layout import (
    DROP_LIFE,
    DROP_SIZE,
    DROP_SLOTS,
    DROP_VX,
    DROP_VY,
    DROP_X,
    DROP_Y,
    DROPS,
)
from retrospeedlab.games.cinderhook.solids import solid_pixel
from retrospeedlab.games.cinderhook.terrain import Course
from retrospeedlab.games.cinderhook.tuning import FALL_LIMIT, SUBPIXELS
from retrospeedlab.games.shared.ram import Memory, set_byte, set_word, signed_byte, signed_word, word

DROP_GRAVITY = 3
DROP_TERMINAL = 96
DROP_LIFE_FRAMES = 0xFF
SPREAD_STEP = 14
LIFT_BASE, LIFT_STEP, LIFT_FALLOFF = 22, 12, 6
DROP_RADIUS = 3
DROPS_END = DROPS + DROP_SLOTS * DROP_SIZE


def drop_bases() -> range:
    return range(DROPS, DROPS_END, DROP_SIZE)


def drop_spot(ram: Memory, base: int) -> tuple[int, int]:
    return word(ram, base + DROP_X) // SUBPIXELS, signed_word(ram, base + DROP_Y) // SUBPIXELS


def clear_drops(ram: bytearray) -> None:
    ram[DROPS:DROPS_END] = bytes(DROPS_END - DROPS)


def launch(ram: bytearray, spot: tuple[int, int], push: tuple[int, int]) -> None:
    for base in drop_bases():
        if ram[base + DROP_LIFE]:
            continue
        ram[base + DROP_LIFE] = DROP_LIFE_FRAMES
        set_word(ram, base + DROP_X, spot[0] * SUBPIXELS)
        set_word(ram, base + DROP_Y, spot[1] * SUBPIXELS)
        set_byte(ram, base + DROP_VX, push[0])
        set_byte(ram, base + DROP_VY, push[1])
        return


def spit(ram: bytearray, center: tuple[int, int], below: int, spread: int) -> None:
    for lane in range(-spread, spread + 1):
        lift = LIFT_BASE + LIFT_STEP * spread - abs(lane) * LIFT_FALLOFF
        launch(ram, (center[0] + lane * 4, center[1] + below), (lane * SPREAD_STEP, -lift))


def move_drop(ram: bytearray, course: Course, base: int) -> None:
    ram[base + DROP_LIFE] -= 1
    vy = min(DROP_TERMINAL, signed_byte(ram, base + DROP_VY) + DROP_GRAVITY)
    set_byte(ram, base + DROP_VY, vy)
    set_word(ram, base + DROP_X, max(0, word(ram, base + DROP_X) + signed_byte(ram, base + DROP_VX)))
    set_word(ram, base + DROP_Y, signed_word(ram, base + DROP_Y) + vy)
    x, y = drop_spot(ram, base)
    if solid_pixel(course, x, y) or y > FALL_LIMIT or not ram[base + DROP_LIFE]:
        ram[base + DROP_LIFE] = 0
        if y <= FALL_LIMIT:
            spray(ram, (x, y - 2), SPLASH, 3, (0, -4))


def update_drops(ram: bytearray, course: Course) -> None:
    for base in drop_bases():
        if ram[base + DROP_LIFE]:
            move_drop(ram, course, base)


def drop_hit(ram: Memory) -> bool:
    box = hero_box(ram)
    for base in drop_bases():
        if not ram[base + DROP_LIFE]:
            continue
        x, y = drop_spot(ram, base)
        if overlaps(box, (x - DROP_RADIUS, y - DROP_RADIUS, x + DROP_RADIUS, y + DROP_RADIUS)):
            return True
    return False
