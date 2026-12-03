import random
from pathlib import Path

import numpy as np

from retrospeedlab.engine.collection import GAMES_COLLECTION, cartridge_name
from retrospeedlab.engine.console import Console
from retrospeedlab.games.floeporter import cartridge
from retrospeedlab.games.floeporter.codes import CLEAR, FINALE, INTRO, PLAY
from retrospeedlab.games.floeporter.floes import FIRST_FLOE, FLOES
from retrospeedlab.games.floeporter.layout import FLOE, MODE, MOVES, ROOM
from retrospeedlab.games.shared.pad import buttons_of
from retrospeedlab.games.speedrun.floeporter import (
    ACTION_TABLE,
    ACTIONS,
    FRAMES_PER_DECISION,
    STAGE_CLASSES,
    FirstFloe,
    FloeporterMenu,
    FloeporterRam,
    Wrapper,
)
from retrospeedlab.search.environment.levels import level_map
from retrospeedlab.search.environment.wrapper import lost_life
from retrospeedlab.search.ram import viewed
from retrospeedlab.search.route.route_map import RouteMap
from tests.games.floeporter.helpers import full_run, playing, press, tap
from tests.games.floeporter.pilot import walk
from tests.games.floeporter.solver import by_moves, solve
from tests.games.floeporter.test_floeporter_rules import settle, staged

COLLECTION = GAMES_COLLECTION
NINE_BUTTONS = 9
B_SLOT, START_SLOT, A_SLOT = 0, 3, 8
FLOE_TITLES = ["First Floe", "Snowcomb", "Crackwater", "Cargo Narrows", "Brittle Reach", "Long Dark", "The Thaw"]
NOISE_SAMPLES = 600
NOISE_SEED = 18
NOISE_MODES = (INTRO, PLAY, CLEAR)
SAMPLES = 50


def info(ram: bytes | bytearray) -> FloeporterRam:
    return FloeporterRam.from_ram(ram)


def test_the_wrapper_maps_every_floe_to_a_stage() -> None:
    mapped = level_map(Wrapper.levels, Wrapper.state_classes)

    assert list(mapped) == FLOE_TITLES
    assert list(mapped.values()) == [(stage.__name__,) for stage in STAGE_CLASSES]
    assert ACTION_TABLE.shape == (len(ACTIONS), FRAMES_PER_DECISION, NINE_BUTTONS)


def test_one_action_presses_start_and_none_undoes_or_restarts() -> None:
    assert ACTION_TABLE[:, :, START_SLOT].any(axis=1).sum() == 1
    assert not ACTION_TABLE[:, :, B_SLOT].any() and not ACTION_TABLE[:, :, A_SLOT].any()


def test_the_menu_hands_over_to_the_first_floe() -> None:
    ram = bytearray(cartridge.RAM_SIZE)
    cartridge.reset(ram, False)
    menu = FloeporterMenu()
    menu.reset(info(ram))
    assert menu.step(info(ram))[3] is None
    press(ram, "START", 1)

    assert menu.step(info(ram))[3] is FirstFloe


def test_a_stage_hands_over_on_the_next_floe() -> None:
    ram = playing()
    stage = FirstFloe()
    stage.reset(info(ram))
    ram[MODE], ram[FLOE], ram[ROOM] = INTRO, 1, 0

    assert stage.step(info(ram))[3] is STAGE_CLASSES[1]


def test_progress_grows_with_every_room_of_the_full_run() -> None:
    cleared = [info(ram).progress() for ram in full_run() if ram[MODE] == CLEAR]
    rooms = sum(len(floe.rooms) for floe in FLOES)

    assert len(set(cleared)) == rooms - 1 and cleared == sorted(cleared)


def test_progress_rewards_a_crate_closer_to_its_dock_lined_up_with_it_and_docked_most() -> None:
    plans = (
        ("@o....", "......", ".....x"),
        ("......", "..@o..", ".....x"),
        ("......", "..@o.x", "......"),
        ("......", "....@O", "......"),
    )
    readings = [info(staged(plan)).progress() for plan in plans]

    assert readings == sorted(set(readings)) and readings[3] - readings[2] > readings[2] - readings[0]


def test_undo_takes_progress_back_instead_of_adding_any() -> None:
    ram = playing()
    plan = solve(FIRST_FLOE[0], by_moves)
    assert plan is not None
    walk(ram, plan[:-2])
    settle(ram)
    before = info(ram).progress()
    walk(ram, plan[-2:-1])
    settle(ram)
    tap(ram, "A")

    assert info(ram).progress() == before


def test_a_frozen_crate_or_a_stranded_porter_fails_the_attempt() -> None:
    frozen, stranded, free = staged(("#o@", ".x.")), staged(("@--", ".##", ".ox")), staged(("@o.x",))
    press(stranded, "RIGHT", 1)
    press(stranded, "", FRAMES_PER_DECISION)
    press(stranded, "RIGHT", 1)

    assert info(frozen).failed() and info(stranded).failed() and not info(free).failed()


def test_the_ram_reports_position_level_and_story_values() -> None:
    reading = info(playing())

    assert reading.playing() and not reading.failed() and not reading.finished()
    assert reading.position() is not None and reading.level() == 0 and reading.remaining_lives() is None
    shown = viewed(FloeporterRam.shown_fields(), dict(reading.describe()))
    assert shown == {"Floe": 1, "Room": 1, "Moves": 0, "Par": FIRST_FLOE[0].par, "Crates home": 0, "Ice cracked": 0}
    assert len(reading.dynamics()) == len(reading.crates()) + 1


def test_moves_and_undos_never_count_as_a_lost_life() -> None:
    frames = full_run()
    lost = [
        index
        for index, (before, after) in enumerate(zip(frames, frames[1:]))
        if lost_life(info(before).remaining_lives(), info(after))
    ]

    assert not lost and all(info(ram).remaining_lives() is None for ram in frames[:: len(frames) // SAMPLES])


def test_any_memory_reads_without_crashing() -> None:
    noise = random.Random(NOISE_SEED)
    for sample in range(NOISE_SAMPLES):
        ram = bytearray(noise.randbytes(cartridge.RAM_SIZE))
        if sample % 3 == 0:
            ram = bytearray(b"\xff" * cartridge.RAM_SIZE)
        ram[MODE] = NOISE_MODES[sample % len(NOISE_MODES)]
        ram[FLOE] = sample % (len(FLOES) + 2)
        ram[ROOM] = sample % 5
        reading = info(ram)
        reading.progress()
        reading.position()
        reading.describe()
        reading.dynamics()
        reading.failed()


def test_the_wrapper_reads_the_console_ram(tmp_path: Path) -> None:
    console = Console(COLLECTION, cartridge_name(COLLECTION, "floeporter"), False)
    wrapper = Wrapper(console, RouteMap(tmp_path / "route.json"))
    console.step(np.array(buttons_of("START"), dtype=np.int8))

    assert wrapper.read_ram().mode == INTRO


def test_the_full_route_wins_from_power_on_clearing_every_room_at_par() -> None:
    frames = full_run()
    finished = [
        (ram[FLOE], ram[ROOM], ram[MOVES])
        for before, ram in zip(frames, frames[1:])
        if ram[MODE] != before[MODE] and ram[MODE] in (CLEAR, FINALE)
    ]
    pars = [(number, index, room.par) for number, floe in enumerate(FLOES) for index, room in enumerate(floe.rooms)]

    assert cartridge.won(frames[-1]) and not any(cartridge.won(ram) for ram in frames[:-1])
    assert finished == pars and not any(info(ram).failed() for ram in frames)
