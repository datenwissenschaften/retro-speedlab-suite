from retrospeedlab.games.hailward.boats import afloat, boat_x
from retrospeedlab.games.hailward.codes import GUST_BANNER, HAIL, KNOT, SHARD, THUNDER
from retrospeedlab.games.hailward.effects import banner, signal
from retrospeedlab.games.hailward.hail import drop_hail
from retrospeedlab.games.hailward.layout import (
    BOLT,
    BOLT_X,
    GUST_SIDE,
    RNG,
    SPAWN_TIMER,
    THUNDER_TIMER,
    THUNDER_X,
    WAVE_CLOCK,
    WIND,
)
from retrospeedlab.games.hailward.tuning import COAST_EDGE, SCREEN_WIDTH, SPAWN_Y, SUBPIXELS, VILLAGE_TOP
from retrospeedlab.games.hailward.waves import Wave
from retrospeedlab.games.shared.lcg import next_random
from retrospeedlab.games.shared.ram import Memory, set_byte, set_word, signed_byte, word

FIRST_SPAWN = 40
SEA_RIGHT = 250
BOAT_LEAD = 18
THUNDER_MARGIN = 64
THUNDER_SPEED = 4
THUNDER_START = (SCREEN_WIDTH + THUNDER_MARGIN * 2) * SUBPIXELS
THUNDER_Y = 54
THUNDER_LEFT, THUNDER_RIGHT = 24, 232
KNOT_FALL = 8
BOLT_FRAMES = 12
BOLT_CHANCE = 2
WIND_EVERY = 4
EDGE = 4


def random(ram: bytearray) -> int:
    return next_random(ram, RNG)


def thunder_x(ram: Memory) -> int:
    return word(ram, THUNDER_X) // SUBPIXELS - THUNDER_MARGIN


def start_storm(ram: bytearray, wave: Wave) -> None:
    ram[SPAWN_TIMER], ram[GUST_SIDE] = FIRST_SPAWN, 1
    set_byte(ram, WIND, wave.wind.base + wave.wind.gust)
    set_word(ram, THUNDER_X, THUNDER_START)
    ram[THUNDER_TIMER] = wave.piece.knot_every


def target_x(ram: bytearray, wave: Wave) -> int:
    pick, boats = random(ram), afloat(ram)
    if pick < wave.storm.village_share:
        return EDGE + random(ram) % (COAST_EDGE - 2 * EDGE)
    if pick < wave.storm.village_share + wave.storm.boat_share and boats:
        return boat_x(ram, boats[random(ram) % len(boats)]) - BOAT_LEAD
    return COAST_EDGE + EDGE + random(ram) % (SEA_RIGHT - COAST_EDGE - EDGE)


def spawn_x(ram: bytearray, target: int, fall_speed: int) -> int:
    frames = (VILLAGE_TOP - SPAWN_Y) * SUBPIXELS // fall_speed
    drift = signed_byte(ram, WIND) * frames // SUBPIXELS
    return max(EDGE, min(SCREEN_WIDTH - EDGE, target - drift))


def spawn_hail(ram: bytearray, wave: Wave) -> None:
    if ram[SPAWN_TIMER]:
        ram[SPAWN_TIMER] -= 1
        return
    storm = wave.storm
    ram[SPAWN_TIMER] = storm.every + random(ram) % (storm.jitter + 1)
    kind = SHARD if random(ram) < storm.shard_chance else HAIL
    fall_speed = 16 + random(ram) % 5 if kind == SHARD else 11 + random(ram) % 4
    target = target_x(ram, wave)
    drop_hail(ram, kind, (spawn_x(ram, target, fall_speed), SPAWN_Y), (0, fall_speed))


def update_wind(ram: bytearray, wave: Wave) -> None:
    wind = wave.wind
    if wind.every and word(ram, WAVE_CLOCK) % wind.every == 0:
        ram[GUST_SIDE] ^= 1
        banner(ram, GUST_BANNER, ram[GUST_SIDE])
    target = wind.base + (wind.gust if ram[GUST_SIDE] else -wind.gust)
    current = signed_byte(ram, WIND)
    if word(ram, WAVE_CLOCK) % WIND_EVERY == 0 and current != target:
        set_byte(ram, WIND, current + (1 if target > current else -1))


def update_thunder(ram: bytearray, wave: Wave) -> None:
    if not wave.piece.knot_every:
        return
    x = word(ram, THUNDER_X)
    set_word(ram, THUNDER_X, x - THUNDER_SPEED if x > THUNDER_SPEED else THUNDER_START)
    ram[BOLT] = max(0, ram[BOLT] - 1)
    if not ram[BOLT] and random(ram) < BOLT_CHANCE:
        ram[BOLT], ram[BOLT_X] = BOLT_FRAMES, COAST_EDGE + random(ram) % (SEA_RIGHT - COAST_EDGE)
        signal(ram, THUNDER)
    if ram[THUNDER_TIMER]:
        ram[THUNDER_TIMER] -= 1
        return
    if THUNDER_LEFT <= thunder_x(ram) <= THUNDER_RIGHT:
        drop_hail(ram, KNOT, (thunder_x(ram), THUNDER_Y), (0, KNOT_FALL))
        ram[THUNDER_TIMER] = wave.piece.knot_every


def update_storm(ram: bytearray, wave: Wave) -> None:
    update_wind(ram, wave)
    update_thunder(ram, wave)
    spawn_hail(ram, wave)
