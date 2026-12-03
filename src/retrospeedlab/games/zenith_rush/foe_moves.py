from collections.abc import Callable

from retrospeedlab.games.shared.ram import signed_word
from retrospeedlab.games.zenith_rush.bullets import aimed_fan, fan, spawn_bullet
from retrospeedlab.games.zenith_rush.codes import (
    DARTER,
    FENCE,
    FOE_FIRE,
    GNAT,
    HAULER,
    LANCER,
    MINE,
    NEEDLE,
    PELLET,
    POD,
    SHELL,
    STORM,
    STRIKE,
    TURRET,
    WARN,
)
from retrospeedlab.games.zenith_rush.effects import signal
from retrospeedlab.games.zenith_rush.foes import FOE_BASES, KINDS, foe_x, foe_y, put, remove_foe, spawn_foe, timer
from retrospeedlab.games.zenith_rush.layout import (
    FOE_AUX,
    FOE_FLASH,
    FOE_KIND,
    FOE_PARAM,
    FOE_TIMER,
    FOE_X,
    FOE_Y,
    SHIP_X,
    SHIP_Y,
)
from retrospeedlab.games.zenith_rush.trig import DOWN, sine
from retrospeedlab.games.zenith_rush.tuning import SUB

POD_DESCENT = 20
POD_SHOTS = (24, 64, 104)
POD_LEAVE = 150
DARTER_SWING = 36
DARTER_FALL = 16
DARTER_SHOT = 48
GNAT_HOMING = 4
GNAT_HOMING_RANGE = 40
LANCER_SPEED = 20
LANCER_RELOAD = 40
LANCER_REACH = 6
SHELL_FALL = 8
SHELL_PERIOD = 100
TURRET_PERIOD = 90
STORM_DESCENT = 16
STORM_PERIOD = 150
STORM_WARN_AT = 80
STORM_STRIKE_AT = 125
STORM_CYCLES = 3
MINE_HOMING = 6
HAULER_FALL = 5
HAULER_DROP = 64
LEAVE_SPEED = 16
PELLET_SPEED = 22
NEEDLE_SPEED = 44
FAN_SPREAD = 4
BOTTOM_EXIT = 272
SIDE_EXIT = 40
TOP_EXIT = -40
FIRING_TOP, FIRING_BOTTOM = 8, 200
POINT_BLANK = 16


def nudge(ram: bytearray, base: int, offset: int, amount: int) -> None:
    put(ram, base + offset, signed_word(ram, base + offset) + amount)


def toward(ram: bytes | bytearray, base: int, step: int) -> int:
    gap = ram[SHIP_X] - foe_x(ram, base)
    return step if gap > 0 else -step if gap < 0 else 0


def centre(ram: bytes | bytearray, base: int) -> tuple[int, int]:
    return signed_word(ram, base + FOE_X), signed_word(ram, base + FOE_Y)


def on_screen(ram: bytes | bytearray, base: int) -> bool:
    return FIRING_TOP < foe_y(ram, base) < FIRING_BOTTOM


def can_fire(ram: bytes | bytearray, base: int) -> bool:
    return on_screen(ram, base) and foe_y(ram, base) < ram[SHIP_Y] - POINT_BLANK


def can_aim(ram: bytes | bytearray, base: int) -> bool:
    return on_screen(ram, base) and abs(foe_y(ram, base) - ram[SHIP_Y]) > POINT_BLANK


def move_gnat(ram: bytearray, base: int) -> None:
    nudge(ram, base, FOE_Y, ram[base + FOE_PARAM])
    if foe_y(ram, base) < ram[SHIP_Y] - GNAT_HOMING_RANGE:
        nudge(ram, base, FOE_X, toward(ram, base, GNAT_HOMING))


def move_darter(ram: bytearray, base: int) -> None:
    swing = sine(timer(ram, base) + ram[base + FOE_PARAM]) * DARTER_SWING * SUB // 64
    put(ram, base + FOE_X, signed_word(ram, base + FOE_AUX) + swing)
    nudge(ram, base, FOE_Y, DARTER_FALL)
    if timer(ram, base) == DARTER_SHOT and can_aim(ram, base):
        aimed_fan(ram, PELLET, *centre(ram, base), 1, 0, PELLET_SPEED)


def move_pod(ram: bytearray, base: int) -> None:
    if timer(ram, base) >= POD_LEAVE:
        nudge(ram, base, FOE_Y, -LEAVE_SPEED)
        return
    if foe_y(ram, base) < ram[base + FOE_PARAM]:
        nudge(ram, base, FOE_Y, POD_DESCENT)
        put(ram, base + FOE_TIMER, 0)
        return
    if timer(ram, base) in POD_SHOTS and can_aim(ram, base):
        aimed_fan(ram, PELLET, *centre(ram, base), 1, 0, PELLET_SPEED)


def move_lancer(ram: bytearray, base: int) -> None:
    heading = 1 if signed_word(ram, base + FOE_AUX) < 128 * SUB else -1
    nudge(ram, base, FOE_X, heading * LANCER_SPEED)
    aligned = abs(ram[SHIP_X] - foe_x(ram, base)) < LANCER_REACH
    if aligned and timer(ram, base) >= LANCER_RELOAD and can_fire(ram, base):
        x, y = centre(ram, base)
        spawn_bullet(ram, NEEDLE, x, y + 6 * SUB, DOWN, NEEDLE_SPEED)
        signal(ram, FOE_FIRE)
        put(ram, base + FOE_TIMER, 0)


def move_shell(ram: bytearray, base: int) -> None:
    nudge(ram, base, FOE_Y, SHELL_FALL)
    if (timer(ram, base) + ram[base + FOE_PARAM]) % SHELL_PERIOD == 0 and can_fire(ram, base):
        fan(ram, PELLET, *centre(ram, base), DOWN, 3, FAN_SPREAD, PELLET_SPEED)


def move_turret(ram: bytearray, base: int) -> None:
    if (timer(ram, base) + ram[base + FOE_PARAM]) % TURRET_PERIOD == 0 and can_aim(ram, base):
        aimed_fan(ram, PELLET, *centre(ram, base), 1, 0, PELLET_SPEED)


def storm_phase(ram: bytes | bytearray, base: int) -> int:
    settled = foe_y(ram, base) >= ram[base + FOE_PARAM] and timer(ram, base) < STORM_PERIOD * STORM_CYCLES
    return timer(ram, base) % STORM_PERIOD if settled else 0


def storm_warning(ram: bytes | bytearray, base: int) -> bool:
    return STORM_WARN_AT <= storm_phase(ram, base) < STORM_STRIKE_AT


def storm_striking(ram: bytes | bytearray, base: int) -> bool:
    return storm_phase(ram, base) >= STORM_STRIKE_AT


def move_storm(ram: bytearray, base: int) -> None:
    if timer(ram, base) >= STORM_PERIOD * STORM_CYCLES:
        nudge(ram, base, FOE_Y, -LEAVE_SPEED)
        return
    if foe_y(ram, base) < ram[base + FOE_PARAM]:
        nudge(ram, base, FOE_Y, STORM_DESCENT)
        put(ram, base + FOE_TIMER, 0)
        return
    phase = storm_phase(ram, base)
    if phase == STORM_WARN_AT:
        signal(ram, WARN)
    elif phase == STORM_STRIKE_AT:
        signal(ram, STRIKE)


def move_mine(ram: bytearray, base: int) -> None:
    nudge(ram, base, FOE_X, toward(ram, base, MINE_HOMING))


def move_hauler(ram: bytearray, base: int) -> None:
    nudge(ram, base, FOE_Y, HAULER_FALL)
    if timer(ram, base) % HAULER_DROP == HAULER_DROP // 2 and 0 < foe_y(ram, base) < FIRING_BOTTOM:
        spawn_foe(ram, MINE, foe_x(ram, base), foe_y(ram, base) + 12, 0)


def drift(ram: bytearray, base: int) -> None:
    return None


MOVES: dict[int, Callable[[bytearray, int], None]] = {
    GNAT: move_gnat,
    DARTER: move_darter,
    POD: move_pod,
    FENCE: drift,
    LANCER: move_lancer,
    SHELL: move_shell,
    TURRET: move_turret,
    STORM: move_storm,
    MINE: move_mine,
    HAULER: move_hauler,
}


def gone(ram: bytes | bytearray, base: int) -> bool:
    x, y = foe_x(ram, base), foe_y(ram, base)
    return y > BOTTOM_EXIT or y < TOP_EXIT or x < -SIDE_EXIT or x > 256 + SIDE_EXIT


def update_foes(ram: bytearray, scrolled: int) -> None:
    for base in FOE_BASES:
        kind = ram[base + FOE_KIND]
        if not kind:
            continue
        put(ram, base + FOE_TIMER, timer(ram, base) + 1)
        ram[base + FOE_FLASH] = max(0, ram[base + FOE_FLASH] - 1)
        if KINDS[kind].grounded:
            nudge(ram, base, FOE_Y, scrolled * SUB)
        MOVES[kind](ram, base)
        if gone(ram, base):
            remove_foe(ram, base)
