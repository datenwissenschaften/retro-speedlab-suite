from retrospeedlab.games.goose_joust.body import spot, wrapped
from retrospeedlab.games.goose_joust.codes import ERUPT
from retrospeedlab.games.goose_joust.layout import (
    CLOCK,
    EMBER_LIVE,
    EMBER_SIZE,
    EMBER_SLOTS,
    EMBER_VX,
    EMBER_VY,
    EMBER_X,
    EMBER_Y,
    EMBERS,
)
from retrospeedlab.games.goose_joust.riders import daze, riding
from retrospeedlab.games.goose_joust.tuning import DAZE_FRAMES, FLOOR_TOP, SUB, WIDE
from retrospeedlab.games.shared.ram import Memory, set_byte, set_word, signed_byte, word

FORGE_X, FORGE_Y = 104, 168
FORGE_PERIOD, FORGE_WARNING = 420, 70
LAUNCHES = ((-9, -47), (3, -53), (12, -43))
EMBER_GRAVITY = 1
SCORCH_X, SCORCH_Y = 7, 9
BODY_MIDDLE = 8
EMBER_BASES = tuple(EMBERS + slot * EMBER_SIZE for slot in range(EMBER_SLOTS))


def forge_warning(time: int) -> bool:
    return time % FORGE_PERIOD >= FORGE_PERIOD - FORGE_WARNING


def ember_spot(ram: Memory, base: int) -> tuple[int, int]:
    return word(ram, base + EMBER_X) // SUB, word(ram, base + EMBER_Y) // SUB


def live_embers(ram: Memory) -> list[int]:
    return [base for base in EMBER_BASES if ram[base + EMBER_LIVE]]


def erupt(ram: bytearray) -> None:
    for base, (vx, vy) in zip(EMBER_BASES, LAUNCHES):
        set_word(ram, base + EMBER_X, FORGE_X * SUB)
        set_word(ram, base + EMBER_Y, FORGE_Y * SUB)
        set_byte(ram, base + EMBER_VX, vx)
        set_byte(ram, base + EMBER_VY, vy)
        ram[base + EMBER_LIVE] = 1


def drift(ram: bytearray, base: int) -> None:
    vy = signed_byte(ram, base + EMBER_VY) + EMBER_GRAVITY
    set_byte(ram, base + EMBER_VY, vy)
    set_word(ram, base + EMBER_X, (word(ram, base + EMBER_X) + signed_byte(ram, base + EMBER_VX)) % WIDE)
    set_word(ram, base + EMBER_Y, max(0, word(ram, base + EMBER_Y) + vy))
    if word(ram, base + EMBER_Y) // SUB > FLOOR_TOP:
        ram[base + EMBER_LIVE] = 0


def touching(ram: Memory, base: int, x: int, y: int) -> bool:
    ex, ey = ember_spot(ram, base)
    return abs(wrapped(ex - x)) < SCORCH_X and abs(ey - y + BODY_MIDDLE) < SCORCH_Y


def scorched(ram: Memory, x: int, y: int) -> bool:
    return any(touching(ram, base, x, y) for base in live_embers(ram))


def singe_rivals(ram: bytearray) -> None:
    for base in riding(ram):
        if scorched(ram, *spot(ram, base)):
            daze(ram, base, DAZE_FRAMES)


def stoke_forge(ram: bytearray) -> int:
    time = word(ram, CLOCK)
    for base in live_embers(ram):
        drift(ram, base)
    singe_rivals(ram)
    if time % FORGE_PERIOD:
        return 0
    erupt(ram)
    return ERUPT
