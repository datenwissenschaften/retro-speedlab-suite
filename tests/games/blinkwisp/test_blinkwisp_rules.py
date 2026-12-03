from retrospeedlab.games.blinkwisp import cartridge
from retrospeedlab.games.blinkwisp.areas import AREAS
from retrospeedlab.games.blinkwisp.body import fits, hero_center
from retrospeedlab.games.blinkwisp.codes import CLEAR, DYING, EAST, NEXT_AREA, NORTH, SOUTH, WEST, WIN
from retrospeedlab.games.blinkwisp.grid import ROOMS
from retrospeedlab.games.blinkwisp.layout import AREA, DEATHS, HEALTH, MODE, ROOM
from retrospeedlab.games.blinkwisp.rooms import arrival, enter_room
from retrospeedlab.games.blinkwisp.tuning import COLUMNS, MAX_HEALTH, ROWS, TILE
from retrospeedlab.games.shared.pad import buttons_of
from retrospeedlab.games.speedrun.routes import load_route, route_frames
from tests.games.blinkwisp.pilot import Pilot
from tests.games.blinkwisp.runs import (
    FULL_RUN,
    bank_shortcut,
    full_run,
    lamplit_hall,
    started,
    started_at,
    stepping_shortcut,
)

OPPOSITE = {EAST: WEST, WEST: EAST, NORTH: SOUTH, SOUTH: NORTH}
HALF_TILE = TILE // 2


def replayed(presses: list[str]) -> bytearray:
    ram = bytearray(cartridge.RAM_SIZE)
    cartridge.reset(ram, False)
    for names in presses:
        cartridge.step(ram, buttons_of(names))
    return ram


def area_one() -> Pilot:
    pilot = started()
    lamplit_hall(pilot)
    return pilot


def test_the_scripted_run_clears_area_one() -> None:
    pilot = area_one()
    assert pilot.ram[MODE] == CLEAR
    assert pilot.ram[DEATHS] == 0


def test_the_game_is_deterministic() -> None:
    pilot = area_one()
    assert replayed(pilot.presses) == pilot.ram


def test_a_savestate_resumes_the_same_game() -> None:
    pilot = area_one()
    half = len(pilot.presses) // 2
    saved = bytes(replayed(pilot.presses[:half]))
    resumed = bytearray(saved)
    for names in pilot.presses[half:]:
        cartridge.step(resumed, buttons_of(names))
    assert resumed == pilot.ram


def test_falling_into_a_pit_respawns_at_the_room_entry() -> None:
    pilot = started()
    pilot.walk_to(120, 104)
    pilot.throw("UP")
    pilot.next_room("RIGHT")
    entry = hero_center(pilot.ram)
    pilot.press("RIGHT", 70)
    assert pilot.ram[MODE] == DYING
    pilot.playing()
    assert hero_center(pilot.ram) == entry
    assert pilot.ram[DEATHS] == 1
    assert pilot.ram[HEALTH] == MAX_HEALTH


def test_moths_hurt_nell() -> None:
    pilot = started_at(2)
    pilot.press("", 400)
    assert pilot.ram[HEALTH] < MAX_HEALTH or pilot.ram[MODE] == DYING


def test_every_exit_lands_on_open_floor() -> None:
    for area, rooms in enumerate(ROOMS):
        for room in rooms:
            for (edge, tile), target in room.exits.items():
                if target == NEXT_AREA:
                    continue
                along = tile * TILE + HALF_TILE
                x, y = arrival(edge, along, along)
                ram = bytearray(cartridge.RAM_SIZE)
                ram[AREA] = area
                enter_room(ram, target, x, y)
                assert fits(ram, ROOMS[area][target], x, y), (AREAS[area].name, target, edge, tile)
                assert (OPPOSITE[edge], tile) in ROOMS[area][target].exits


def test_rooms_fill_the_playfield() -> None:
    assert all(len(room.tiles) == COLUMNS * ROWS for rooms in ROOMS for room in rooms)


def test_the_shortcuts_skip_a_room() -> None:
    pilot = started()
    stepping_shortcut(pilot)
    assert pilot.ram[ROOM] == 4
    pilot = started_at(1)
    bank_shortcut(pilot)
    assert pilot.ram[ROOM] == 3


def test_the_pilot_flies_the_committed_route() -> None:
    assert full_run() == load_route(FULL_RUN)


def test_the_full_route_beats_the_game_from_power_on() -> None:
    ram = bytearray(cartridge.RAM_SIZE)
    cartridge.reset(ram, False)
    for buttons in route_frames(load_route(FULL_RUN)):
        cartridge.step(ram, buttons)
    assert ram[MODE] == WIN
