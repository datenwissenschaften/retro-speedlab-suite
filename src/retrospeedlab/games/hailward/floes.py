from retrospeedlab.games.hailward.beam import Beam, covers, gain_charge
from retrospeedlab.games.hailward.codes import DROP, FLOE_BREAK, FOAM, GLITTER
from retrospeedlab.games.hailward.effects import burst, particle, signal
from retrospeedlab.games.hailward.layout import (
    FLOE_FLASH,
    FLOE_HP,
    FLOE_LANE,
    FLOE_SIZE,
    FLOE_SLOTS,
    FLOE_TIMER,
    FLOE_X,
    FLOES,
    FLOES_LEFT,
    WAVE_CLOCK,
)
from retrospeedlab.games.hailward.tuning import FLOE_DRIFT, FLOE_HALF, FLOE_START_X, FLOE_STOP_X, LANES, SUBPIXELS
from retrospeedlab.games.hailward.tuning import FLOE_HP as FULL_FLOE_HP
from retrospeedlab.games.hailward.waves import Wave
from retrospeedlab.games.shared.ram import Memory, set_word, word

FIRST_FLOE = 90
FLOE_CHARGE = 3
BOW_ROOM = 10
DRIP_EVERY = 6


def floe_base(slot: int) -> int:
    return FLOES + slot * FLOE_SIZE


def active_floes(ram: Memory) -> list[int]:
    return [floe_base(slot) for slot in range(FLOE_SLOTS) if ram[floe_base(slot) + FLOE_LANE]]


def floe_spot(ram: Memory, base: int) -> tuple[int, int]:
    return word(ram, base + FLOE_X) // SUBPIXELS, LANES[ram[base + FLOE_LANE] - 1] - 3


def floe_walls(ram: Memory) -> list[tuple[int, int]]:
    return [(ram[base + FLOE_LANE] - 1, floe_spot(ram, base)[0] + FLOE_HALF + BOW_ROOM) for base in active_floes(ram)]


def start_floes(ram: bytearray, wave: Wave) -> None:
    ram[FLOES_LEFT], ram[FLOE_TIMER] = wave.piece.floes, FIRST_FLOE


def spawn_floes(ram: bytearray, wave: Wave) -> None:
    if not ram[FLOES_LEFT]:
        return
    if ram[FLOE_TIMER]:
        ram[FLOE_TIMER] -= 1
        return
    empty = [floe_base(slot) for slot in range(FLOE_SLOTS) if not ram[floe_base(slot) + FLOE_LANE]]
    if not empty:
        return
    base = empty[0]
    ram[base + FLOE_LANE], ram[base + FLOE_FLASH] = 1 + ram[FLOES_LEFT] % len(LANES), 0
    set_word(ram, base + FLOE_X, FLOE_START_X * SUBPIXELS)
    set_word(ram, base + FLOE_HP, FULL_FLOE_HP)
    ram[FLOES_LEFT] -= 1
    ram[FLOE_TIMER] = wave.piece.floe_every


def melt_floe(ram: bytearray, base: int, heat: int) -> None:
    spot = floe_spot(ram, base)
    set_word(ram, base + FLOE_HP, max(0, word(ram, base + FLOE_HP) - heat))
    ram[base + FLOE_FLASH] = 3
    if word(ram, WAVE_CLOCK) % DRIP_EVERY == 0:
        particle(ram, DROP, (spot[0] + word(ram, WAVE_CLOCK) % 9 - 4, spot[1]), (0, -4), 14)
    if word(ram, base + FLOE_HP):
        return
    ram[base : base + FLOE_SIZE] = bytes(FLOE_SIZE)
    burst(ram, GLITTER, spot, 10, 8)
    burst(ram, FOAM, spot, 8, 6)
    gain_charge(ram, FLOE_CHARGE)
    signal(ram, FLOE_BREAK)


def update_floes(ram: bytearray, beam: Beam, flare: Beam | None) -> None:
    for base in active_floes(ram):
        ram[base + FLOE_FLASH] = max(0, ram[base + FLOE_FLASH] - 1)
        x = word(ram, base + FLOE_X)
        if x // SUBPIXELS > FLOE_STOP_X:
            set_word(ram, base + FLOE_X, x - FLOE_DRIFT)
        spot = floe_spot(ram, base)
        if flare is not None and covers(flare, spot[0], spot[1], FLOE_HALF):
            melt_floe(ram, base, flare.heat)
        elif covers(beam, spot[0], spot[1], FLOE_HALF):
            melt_floe(ram, base, beam.heat)
