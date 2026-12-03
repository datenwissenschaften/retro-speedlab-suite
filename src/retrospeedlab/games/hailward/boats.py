from retrospeedlab.games.hailward.beam import Beam, covers
from retrospeedlab.games.hailward.codes import (
    BELL,
    DINGHY,
    GLITTER,
    HOME_POPUP,
    KNOCK,
    SINK,
    SMACK,
    SPLINTER,
    SUNK_POPUP,
    TRAWLER,
)
from retrospeedlab.games.hailward.effects import burst, popup, signal
from retrospeedlab.games.hailward.layout import (
    BOAT_FLASH,
    BOAT_HULL,
    BOAT_KIND,
    BOAT_LANE,
    BOAT_LIT,
    BOAT_SINK,
    BOAT_SIZE,
    BOAT_SLOTS,
    BOAT_X,
    BOATS,
    HOME,
    LAUNCH_TIMER,
    NEXT_KIND,
    NEXT_LANE,
    SAVED,
    SUNK,
)
from retrospeedlab.games.hailward.tuning import (
    BOAT_GAP,
    DRIFT_SPEED,
    ENTRY_X,
    HARBOR_X,
    HIT_FLASH_FRAMES,
    HOME_X,
    LANES,
    MAST_HEIGHT,
    SINK_FRAMES,
    SUBPIXELS,
)
from retrospeedlab.games.hailward.waves import Wave
from retrospeedlab.games.shared.ram import Memory, set_word, word

SPEEDS = {DINGHY: 10, SMACK: 8, TRAWLER: 6}
HULLS = {DINGHY: 1, SMACK: 2, TRAWLER: 3}
HALF_WIDTHS = {DINGHY: 6, SMACK: 8, TRAWLER: 11}
HEIGHTS = {DINGHY: 8, SMACK: 15, TRAWLER: 12}
LIGHT_RADIUS = 7
BYTE = 0xFF
WORD = 0xFFFF


def boat_base(slot: int) -> int:
    return BOATS + slot * BOAT_SIZE


def boat_x(ram: Memory, base: int) -> int:
    return word(ram, base + BOAT_X) // SUBPIXELS


def sailing(ram: Memory, base: int) -> bool:
    return ram[base + BOAT_KIND] in SPEEDS and not ram[base + BOAT_SINK]


def afloat(ram: Memory) -> list[int]:
    return [boat_base(slot) for slot in range(BOAT_SLOTS) if sailing(ram, boat_base(slot))]


def lane_free(ram: Memory, lane: int) -> bool:
    return all(ram[base + BOAT_LANE] != lane or boat_x(ram, base) < ENTRY_X - BOAT_GAP for base in afloat(ram))


def free_lane(ram: Memory) -> int:
    first = ram[NEXT_LANE] % len(LANES)
    for lane in (first, 1 - first):
        if lane_free(ram, lane):
            return lane
    return -1


def launch_boats(ram: bytearray, wave: Wave) -> None:
    if ram[LAUNCH_TIMER]:
        ram[LAUNCH_TIMER] -= 1
        return
    fleet, sailing_now = wave.fleet, len(afloat(ram))
    empty = [boat_base(slot) for slot in range(BOAT_SLOTS) if not ram[boat_base(slot) + BOAT_KIND]]
    lane = free_lane(ram)
    if sailing_now >= fleet.afloat or ram[HOME] + sailing_now >= fleet.quota or not empty or lane < 0:
        return
    base, kind = empty[0], fleet.boats[ram[NEXT_KIND] % len(fleet.boats)]
    ram[base : base + BOAT_SIZE] = bytes(BOAT_SIZE)
    ram[base + BOAT_KIND], ram[base + BOAT_LANE], ram[base + BOAT_HULL] = kind, lane, HULLS[kind]
    set_word(ram, base + BOAT_X, ENTRY_X * SUBPIXELS)
    ram[NEXT_LANE], ram[NEXT_KIND] = 1 - lane, (ram[NEXT_KIND] + 1) & BYTE
    ram[LAUNCH_TIMER] = fleet.launch_gap


def ahead_limit(ram: Memory, base: int, floes: list[tuple[int, int]]) -> int:
    lane, x = ram[base + BOAT_LANE], word(ram, base + BOAT_X)
    boats = [
        word(ram, other + BOAT_X) + BOAT_GAP * SUBPIXELS
        for other in afloat(ram)
        if other != base and ram[other + BOAT_LANE] == lane and word(ram, other + BOAT_X) < x
    ]
    ice = [edge * SUBPIXELS for floe_lane, edge in floes if floe_lane == lane and edge * SUBPIXELS <= x]
    return max(boats + ice, default=0)


def lit_boat(ram: Memory, base: int, beam: Beam) -> bool:
    x = boat_x(ram, base)
    return x < HARBOR_X or covers(beam, x, LANES[ram[base + BOAT_LANE]] - MAST_HEIGHT, LIGHT_RADIUS)


def bring_home(ram: bytearray, base: int) -> None:
    spot = (boat_x(ram, base), LANES[ram[base + BOAT_LANE]] - MAST_HEIGHT)
    ram[base : base + BOAT_SIZE] = bytes(BOAT_SIZE)
    ram[HOME] = min(BYTE, ram[HOME] + 1)
    set_word(ram, SAVED, min(WORD, word(ram, SAVED) + 1))
    popup(ram, spot, HOME_POPUP, ram[HOME])
    burst(ram, GLITTER, spot, 8, 6)
    signal(ram, BELL)


def sail_boat(ram: bytearray, base: int, beam: Beam, fog: bool, floes: list[tuple[int, int]]) -> None:
    ram[base + BOAT_FLASH] = max(0, ram[base + BOAT_FLASH] - 1)
    lit = lit_boat(ram, base, beam)
    ram[base + BOAT_LIT] = int(lit)
    speed = SPEEDS[ram[base + BOAT_KIND]] if lit else 0 if fog else DRIFT_SPEED
    x = word(ram, base + BOAT_X)
    moved = max(x - speed, min(x, ahead_limit(ram, base, floes)))
    set_word(ram, base + BOAT_X, moved)
    if moved // SUBPIXELS <= HOME_X:
        bring_home(ram, base)


def sail_boats(ram: bytearray, beam: Beam, fog: bool, floes: list[tuple[int, int]]) -> None:
    for slot in range(BOAT_SLOTS):
        base = boat_base(slot)
        if ram[base + BOAT_SINK]:
            ram[base + BOAT_SINK] -= 1
            if not ram[base + BOAT_SINK]:
                ram[base : base + BOAT_SIZE] = bytes(BOAT_SIZE)
        elif sailing(ram, base):
            sail_boat(ram, base, beam, fog, floes)


def boat_at(ram: Memory, x: int, y: int) -> int:
    for base in afloat(ram):
        kind, lane_y = ram[base + BOAT_KIND], LANES[ram[base + BOAT_LANE]]
        if abs(x - boat_x(ram, base)) <= HALF_WIDTHS[kind] and lane_y - HEIGHTS[kind] <= y <= lane_y + 2:
            return base
    return -1


def hit_boat(ram: bytearray, base: int, damage: int) -> None:
    spot = (boat_x(ram, base), LANES[ram[base + BOAT_LANE]] - 4)
    ram[base + BOAT_HULL] = max(0, ram[base + BOAT_HULL] - damage)
    ram[base + BOAT_FLASH] = HIT_FLASH_FRAMES
    burst(ram, SPLINTER, spot, 5, 6)
    signal(ram, KNOCK)
    if ram[base + BOAT_HULL]:
        return
    ram[base + BOAT_SINK] = SINK_FRAMES
    ram[SUNK] = min(BYTE, ram[SUNK] + 1)
    popup(ram, spot, SUNK_POPUP, 0)
    signal(ram, SINK)
