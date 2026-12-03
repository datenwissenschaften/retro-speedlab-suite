from dataclasses import dataclass

from retrospeedlab.games.shared.ram import set_word, signed_word, word
from retrospeedlab.games.zenith_rush.codes import DARTER, FENCE, GNAT, HAULER, LANCER, MINE, POD, SHELL, STORM, TURRET
from retrospeedlab.games.zenith_rush.layout import (
    FOE_AUX,
    FOE_FLASH,
    FOE_HP,
    FOE_KIND,
    FOE_PARAM,
    FOE_SIZE,
    FOE_SLOTS,
    FOE_TIMER,
    FOE_X,
    FOE_Y,
    FOES,
)
from retrospeedlab.games.zenith_rush.tuning import SUB


@dataclass(slots=True, frozen=True)
class FoeKind:
    name: str
    hp: int
    score: int
    half_width: int
    half_height: int
    armored: bool
    grounded: bool
    hostile: bool
    target: bool


KINDS = {
    GNAT: FoeKind("Gnat", 1, 100, 6, 6, False, False, True, True),
    DARTER: FoeKind("Darter", 3, 150, 7, 6, False, False, True, True),
    POD: FoeKind("Pod", 12, 300, 7, 7, False, False, True, True),
    FENCE: FoeKind("Fence", 1, 0, 128, 3, False, True, False, False),
    LANCER: FoeKind("Lancer", 4, 250, 7, 5, False, False, True, True),
    SHELL: FoeKind("Shell", 1, 500, 9, 8, True, False, True, True),
    TURRET: FoeKind("Turret", 6, 400, 7, 7, False, True, False, True),
    STORM: FoeKind("Storm", 14, 600, 9, 7, False, False, True, True),
    MINE: FoeKind("Mine", 2, 200, 6, 6, False, True, True, True),
    HAULER: FoeKind("Hauler", 28, 1000, 14, 8, False, False, True, True),
}
FOE_BASES = range(FOES, FOES + FOE_SLOTS * FOE_SIZE, FOE_SIZE)
ENTRY_Y = -16


def foe_x(ram: bytes | bytearray, base: int) -> int:
    return signed_word(ram, base + FOE_X) // SUB


def foe_y(ram: bytes | bytearray, base: int) -> int:
    return signed_word(ram, base + FOE_Y) // SUB


def timer(ram: bytes | bytearray, base: int) -> int:
    return word(ram, base + FOE_TIMER)


def put(ram: bytearray, address: int, value: int) -> None:
    set_word(ram, address, value & 0xFFFF)


def spawn_foe(ram: bytearray, kind: int, x: int, y: int, param: int) -> None:
    for base in FOE_BASES:
        if not ram[base + FOE_KIND]:
            ram[base + FOE_KIND], ram[base + FOE_HP] = kind, KINDS[kind].hp
            ram[base + FOE_PARAM], ram[base + FOE_FLASH] = param, 0
            put(ram, base + FOE_X, x * SUB)
            put(ram, base + FOE_Y, y * SUB)
            put(ram, base + FOE_TIMER, 0)
            put(ram, base + FOE_AUX, x * SUB)
            return


def remove_foe(ram: bytearray, base: int) -> None:
    ram[base + FOE_KIND] = 0
