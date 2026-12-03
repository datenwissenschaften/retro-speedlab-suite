from retrospeedlab.games.counterfall import cartridge
from retrospeedlab.games.counterfall.boss import GUARD_FRAMES, MAX_HP
from retrospeedlab.games.counterfall.codes import (
    BELL_POST,
    DYING,
    EAST,
    EMPTY,
    NEXT_AREA,
    NORTH,
    PLAY,
    SOUTH,
    WEST,
    WIN,
)
from retrospeedlab.games.counterfall.grid import Room
from retrospeedlab.games.counterfall.layout import (
    AREA,
    BOSS_HP,
    BOSS_TIMER,
    BOSS_X,
    CHECK_BELL,
    DEATHS,
    GATE_OPEN,
    GLASS_BROKEN,
    GLASS_BYTES,
    GRAVITY,
    GROUNDED,
    MODE,
    RAM_SIZE,
    WEIGHT_PRESENT,
    WEIGHTS,
)
from retrospeedlab.games.counterfall.rooms import arrival, enter_room
from retrospeedlab.games.counterfall.solids import ballast_top, hero_blocked, hero_pixel
from retrospeedlab.games.counterfall.tuning import COLUMNS, DYING_FRAMES, HERO_HEIGHT, ROWS, SUBPIXELS, TILE
from retrospeedlab.games.counterfall.world_map import BOSS_ROOM, FINAL_AREA, ROOMS
from retrospeedlab.games.shared.ram import set_word
from retrospeedlab.games.speedrun.routes import load_route, route_frames
from tests.games.counterfall.helpers import FULL_RUN, final_ram, playing, press, replay

SETTLE = 90
BRIDGE_X = 8 * TILE + 5
CORRIDOR_FLOOR = 21 * TILE + TILE - HERO_HEIGHT
LOW_DOOR_FLOOR = 17 * TILE + TILE - HERO_HEIGHT
WALKABLE = frozenset({EMPTY, BELL_POST})
OPPOSITE = {EAST: WEST, WEST: EAST, NORTH: SOUTH, SOUTH: NORTH}


def entered(area: int, room: int, x: int, y: int) -> bytearray:
    ram = playing()
    ram[AREA] = area
    enter_room(ram, room, x, y)
    return ram


def test_flipping_needs_a_floor_or_a_ceiling() -> None:
    ram = playing()
    press(ram, "", 10)
    assert ram[GROUNDED] and not ram[GRAVITY]
    press(ram, "A", 1)
    press(ram, "", 1)
    press(ram, "A", 1)
    assert ram[GRAVITY] == 1 and not ram[GROUNDED]
    press(ram, "", SETTLE)
    assert ram[GROUNDED]
    press(ram, "A", 1)
    assert ram[GRAVITY] == 0


def test_spikes_kill_and_kit_respawns_at_the_room_entry() -> None:
    ram = playing()
    start = hero_pixel(ram)
    for _ in range(SETTLE * 3):
        press(ram, "LEFT", 1)
        if ram[MODE] == DYING:
            break
    assert ram[MODE] == DYING and ram[DEATHS] == 1
    press(ram, "", DYING_FRAMES + 1)
    assert ram[MODE] == PLAY and hero_pixel(ram) == start


def test_iron_falls_the_way_kit_falls() -> None:
    ram = entered(1, 1, TILE, CORRIDOR_FLOOR)
    press(ram, "", SETTLE)
    assert ballast_top(ram, 0) == 22 * TILE
    press(ram, "A", 1)
    press(ram, "", SETTLE)
    assert ram[GRAVITY] == 1 and ballast_top(ram, 0) == 10 * TILE


def test_falling_iron_crushes_kit() -> None:
    ram = entered(1, 1, TILE, CORRIDOR_FLOOR)
    press(ram, "", SETTLE)
    while hero_pixel(ram)[0] < BRIDGE_X:
        press(ram, "RIGHT", 1)
    press(ram, "A", 1)
    for _ in range(SETTLE):
        press(ram, "", 1)
        if ram[MODE] == DYING:
            break
    assert ram[MODE] == DYING
    assert ballast_top(ram, 0) < hero_pixel(ram)[1] + HERO_HEIGHT


def test_iron_on_a_plate_opens_the_gate() -> None:
    ram = entered(1, 2, TILE, CORRIDOR_FLOOR)
    press(ram, "", 4)
    assert not ram[GATE_OPEN]
    press(ram, "A", 1)
    press(ram, "", SETTLE)
    assert ram[GATE_OPEN]


def test_falling_iron_breaks_glass() -> None:
    ram = entered(4, 1, 13 * TILE, CORRIDOR_FLOOR)
    press(ram, "", 4)
    press(ram, "A", 1)
    press(ram, "", SETTLE)
    assert any(ram[GLASS_BROKEN : GLASS_BROKEN + GLASS_BYTES])


def test_a_bell_moves_the_respawn_point() -> None:
    ram = entered(0, 1, TILE, LOW_DOOR_FLOOR)
    press(ram, "A", 1)
    for _ in range(SETTLE * 4):
        press(ram, "RIGHT", 1)
        if ram[MODE] == DYING:
            break
    assert ram[CHECK_BELL] == 1 and ram[MODE] == DYING
    press(ram, "", DYING_FRAMES + 1)
    assert abs(hero_pixel(ram)[0] - 12 * TILE) < 2 * TILE


def struck_mawsprocket(clock: int) -> bytearray:
    ram = entered(FINAL_AREA, BOSS_ROOM, 3 * TILE, CORRIDOR_FLOOR + TILE)
    set_word(ram, BOSS_X, 30 * SUBPIXELS)
    ram[BOSS_TIMER] = clock
    press(ram, "A", 1)
    press(ram, "", SETTLE // 3)
    return ram


def test_falling_iron_hurts_the_open_mawsprocket() -> None:
    assert struck_mawsprocket(GUARD_FRAMES)[BOSS_HP] < MAX_HP


def test_the_guarded_mawsprocket_shrugs_off_iron() -> None:
    ram = struck_mawsprocket(0)
    assert ram[BOSS_HP] == MAX_HP
    assert not ram[WEIGHTS + WEIGHT_PRESENT]


def fits(room: Room, x: int, y: int) -> bool:
    return not hero_blocked(bytearray(RAM_SIZE), room, x, y)


def walkable(room: Room, row: int, column: int) -> bool:
    return room.tiles[row * COLUMNS + column] in WALKABLE


def departures(room: Room, edge: int) -> list[tuple[int, int]]:
    if edge in (EAST, WEST):
        column = COLUMNS - 1 if edge == EAST else 0
        rows = range(ROWS - 1)
        return [(0, row * TILE) for row in rows if walkable(room, row, column) and walkable(room, row + 1, column)]
    row = 0 if edge == NORTH else ROWS - 1
    return [(column * TILE + 1, 0) for column in range(COLUMNS) if walkable(room, row, column)]


def test_every_exit_lands_in_open_space() -> None:
    for rooms in ROOMS:
        for room in rooms:
            for edge, target in room.exits.items():
                if target == NEXT_AREA:
                    continue
                landing = rooms[target]
                assert OPPOSITE[edge] in landing.exits, (room.name, landing.name)
                for x, y in departures(room, edge):
                    spot = arrival(edge, x, y)
                    assert fits(landing, *spot), (room.name, landing.name, spot)


def test_the_full_route_beats_the_game() -> None:
    assert final_ram(FULL_RUN)[MODE] == WIN


def test_a_savestate_resumes_the_same_run() -> None:
    inputs = list(route_frames(load_route(FULL_RUN)))
    frames = list(replay(FULL_RUN))
    middle = len(inputs) // 2
    resumed = bytearray(frames[middle - 1])
    for buttons in inputs[middle:]:
        cartridge.step(resumed, buttons)
    assert bytes(resumed) == frames[-1] == final_ram(FULL_RUN)
