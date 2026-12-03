from retrospeedlab.games.caromfist.codes import NONE
from retrospeedlab.games.caromfist.layout import (
    CAMERA,
    FACING,
    FOE_KIND,
    FOE_SIZE,
    FOE_SLOTS,
    FOE_X,
    FOE_Y,
    FOES,
    HERO_X,
    HERO_Y,
)
from retrospeedlab.games.caromfist.tuning import LEFT_WALL, RIGHT_WALL
from retrospeedlab.games.shared.ram import Memory, set_word, word

FOE_BASES = tuple(FOES + slot * FOE_SIZE for slot in range(FOE_SLOTS))


def camera(ram: Memory) -> int:
    return word(ram, CAMERA)


def arena(ram: Memory) -> tuple[int, int]:
    left = camera(ram)
    return left + LEFT_WALL, left + RIGHT_WALL


def hero_spot(ram: Memory) -> tuple[int, int]:
    return word(ram, HERO_X), ram[HERO_Y]


def facing(ram: Memory) -> int:
    return -1 if ram[FACING] else 1


def foe_spot(ram: Memory, base: int) -> tuple[int, int]:
    return word(ram, base + FOE_X), ram[base + FOE_Y]


def place_foe(ram: bytearray, base: int, x: int) -> None:
    left, right = arena(ram)
    set_word(ram, base + FOE_X, max(left, min(right, x)))


def active_foes(ram: Memory) -> list[int]:
    return [base for base in FOE_BASES if ram[base + FOE_KIND] != NONE]


def sign(value: int) -> int:
    return (value > 0) - (value < 0)
