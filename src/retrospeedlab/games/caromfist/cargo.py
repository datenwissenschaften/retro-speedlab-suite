from retrospeedlab.games.caromfist.body import camera, hero_spot, sign
from retrospeedlab.games.caromfist.codes import CHIP, CRATE, EMPTY_CARGO, MUNCH, SMASH
from retrospeedlab.games.caromfist.districts import Cargo
from retrospeedlab.games.caromfist.effects import burst, signal
from retrospeedlab.games.caromfist.layout import (
    CARGO,
    CARGO_KIND,
    CARGO_SIZE,
    CARGO_SLOTS,
    CARGO_X,
    CARGO_Y,
    HEALTH,
    SNACK,
    SNACK_X,
    SNACK_Y,
)
from retrospeedlab.games.caromfist.transitions import clear_cargo
from retrospeedlab.games.caromfist.tuning import CARGO_DEPTH, CARGO_HALF, FULL_HEALTH, SNACK_HEAL, SNACK_REACH
from retrospeedlab.games.shared.ram import Memory, set_word, word

CARGO_END = CARGO + CARGO_SLOTS * CARGO_SIZE
CARGO_BASES = tuple(CARGO + slot * CARGO_SIZE for slot in range(CARGO_SLOTS))
BODY_HALF = 5
CRATE_LIFT = 8


def cargo_spot(ram: Memory, base: int) -> tuple[int, int]:
    return word(ram, base + CARGO_X), ram[base + CARGO_Y]


def load_cargo(ram: bytearray, cargo: Cargo) -> None:
    clear_cargo(ram)
    for base, (kind, offset, y) in zip(CARGO_BASES, cargo):
        ram[base + CARGO_KIND], ram[base + CARGO_Y] = kind, y
        set_word(ram, base + CARGO_X, camera(ram) + offset)


def touching(ram: Memory, base: int, spot: tuple[int, int], half: int) -> bool:
    x, y = cargo_spot(ram, base)
    return bool(ram[base + CARGO_KIND]) and abs(spot[1] - y) < CARGO_DEPTH and abs(spot[0] - x) < CARGO_HALF + half


def loaded(ram: Memory) -> bool:
    return any(ram[CARGO + CARGO_KIND : CARGO_END : CARGO_SIZE])


def detour(ram: Memory, spot: tuple[int, int]) -> int:
    if not loaded(ram):
        return 0
    for base in CARGO_BASES:
        if touching(ram, base, spot, BODY_HALF):
            return sign(spot[1] - ram[base + CARGO_Y]) or -1
    return 0


def pushed_out(ram: Memory, spot: tuple[int, int]) -> int:
    x = spot[0]
    if not loaded(ram):
        return x
    for base in CARGO_BASES:
        if touching(ram, base, (x, spot[1]), BODY_HALF):
            middle = word(ram, base + CARGO_X)
            x = middle + (sign(x - middle) or 1) * (CARGO_HALF + BODY_HALF)
    return x


def break_crate(ram: bytearray, base: int) -> None:
    x, y = cargo_spot(ram, base)
    ram[base + CARGO_KIND] = EMPTY_CARGO
    burst(ram, (x, y - CRATE_LIFT), CHIP, 10, 3)
    signal(ram, SMASH)
    if not ram[SNACK]:
        ram[SNACK], ram[SNACK_Y] = 1, y
        set_word(ram, SNACK_X, x)


def struck_cargo(ram: bytearray, base: int) -> None:
    if ram[base + CARGO_KIND] == CRATE:
        break_crate(ram, base)


def eat_snack(ram: bytearray) -> None:
    if not ram[SNACK]:
        return
    x, y = hero_spot(ram)
    if abs(x - word(ram, SNACK_X)) < SNACK_REACH and abs(y - ram[SNACK_Y]) < CARGO_DEPTH:
        ram[SNACK] = 0
        ram[HEALTH] = min(FULL_HEALTH, ram[HEALTH] + SNACK_HEAL)
        signal(ram, MUNCH)
