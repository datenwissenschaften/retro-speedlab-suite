import random
from pathlib import Path

import numpy as np

from retrospeedlab.engine.collection import GAMES_COLLECTION, cartridge_name
from retrospeedlab.engine.console import Console
from retrospeedlab.games.keytooth import cartridge
from retrospeedlab.games.keytooth.codes import CLEAR, INTRO, PLAY, SHATTER, TITLE
from retrospeedlab.games.keytooth.layout import DEPTH, MODE, ROOM, TEETH
from retrospeedlab.games.shared.pad import buttons_of
from retrospeedlab.games.speedrun.keytooth import (
    ACTION_TABLE,
    LEVEL_NAMES,
    STAGE_CLASSES,
    TOOTH_PROGRESS,
    GatehouseCellar,
    KeytoothMenu,
    KeytoothRam,
    Wrapper,
)
from retrospeedlab.search.environment.levels import level_map
from retrospeedlab.search.environment.wrapper import lost_life
from retrospeedlab.search.ram import viewed
from retrospeedlab.search.route.route_map import RouteMap
from tests.games.keytooth.helpers import emptied, full_run, in_room, playing, powered_on, press

COLLECTION = GAMES_COLLECTION
NINE_BUTTONS = 9
START_SLOT = 3
NOISE_SAMPLES = 400
NOISE_SEED = 12
WORLD_MODES = (PLAY, SHATTER, CLEAR)


def info(ram: bytes | bytearray) -> KeytoothRam:
    return KeytoothRam.from_ram(ram)


def test_the_wrapper_maps_every_floor_to_a_stage() -> None:
    mapped = level_map(Wrapper.levels, Wrapper.state_classes)

    assert list(mapped) == list(LEVEL_NAMES)
    assert list(mapped.values()) == [(stage.__name__,) for stage in STAGE_CLASSES]
    assert ACTION_TABLE.shape[2] == NINE_BUTTONS


def test_one_action_presses_start() -> None:
    assert ACTION_TABLE[:, :, START_SLOT].any(axis=1).sum() == 1


def test_the_menu_hands_over_to_the_first_floor() -> None:
    ram = powered_on(False)
    menu = KeytoothMenu()
    menu.reset(info(ram))
    assert menu.step(info(ram))[3] is None
    press(ram, "START", 1)

    assert menu.step(info(ram))[3] is GatehouseCellar


def test_a_stage_ends_on_a_shatter_and_hands_over_on_a_cleared_floor() -> None:
    ram = playing()
    stage = GatehouseCellar()
    stage.reset(info(ram))
    ram[MODE] = SHATTER
    assert stage.step(info(ram))[1]

    ram[MODE], ram[DEPTH] = INTRO, 1
    assert stage.step(info(ram))[3] is STAGE_CLASSES[1]


def test_progress_grows_as_tine_walks_to_the_next_door() -> None:
    ram = playing()
    before = info(ram).progress()
    press(ram, "RIGHT", 30)

    assert info(ram).progress() > before


def test_progress_grows_room_by_room_along_the_full_route() -> None:
    frames = full_run()
    entered = [info(ram).progress() for ram, after in zip(frames, frames[1:]) if ram[ROOM] != after[ROOM]]

    assert max(entered) > 0
    assert all(info(ram).progress() >= 0 for ram in frames[::50])


def test_progress_counts_kills_in_a_trap_room() -> None:
    ram = in_room(0, 3, (7, 3), 5)
    before = info(ram).progress()
    emptied(ram)
    press(ram, "", 1)

    assert info(ram).progress() > before


def test_progress_values_every_tooth_kept() -> None:
    ram = playing()
    before = info(ram).progress()
    ram[TEETH] -= 1

    assert info(ram).progress() == before - TOOTH_PROGRESS


def test_progress_is_zero_off_the_floors_whatever_the_teeth() -> None:
    ram = playing()
    ram[MODE] = TITLE

    assert info(ram).progress() == 0


def test_the_ram_reports_position_level_and_story_values() -> None:
    reading = info(playing())

    assert reading.playing() and not reading.failed() and not reading.finished()
    assert reading.position() is not None and reading.level() == 0 and reading.remaining_lives() is None
    shown = viewed(KeytoothRam.shown_fields(), dict(reading.describe()))
    assert shown == {"Floor": 1, "Teeth": 5, "Doors opened": 0, "Foes in room": 0, "Lockwarden": 0}
    assert len(reading.dynamics()) == 4


def test_spending_a_tooth_on_a_door_is_not_a_lost_life() -> None:
    ram = emptied(in_room(0, 6, (7, 11), 3))
    before = info(ram)
    press(ram, "DOWN", 10)

    assert ram[TEETH] == 2
    assert not lost_life(before.remaining_lives(), info(ram)) and not info(ram).failed()


def test_any_memory_reads_without_crashing() -> None:
    noise = random.Random(NOISE_SEED)
    for sample in range(NOISE_SAMPLES):
        ram = bytearray(noise.randbytes(cartridge.RAM_SIZE))
        ram[MODE] = WORLD_MODES[sample % len(WORLD_MODES)]
        ram[DEPTH] = sample % 8
        reading = info(ram)
        reading.progress()
        reading.position()
        reading.describe()
        reading.dynamics()


def test_the_wrapper_reads_the_console_ram(tmp_path: Path) -> None:
    console = Console(COLLECTION, cartridge_name(COLLECTION, "keytooth"), False)
    wrapper = Wrapper(console, RouteMap(tmp_path / "route.json"))
    console.step(np.array(buttons_of("START"), dtype=np.int8))

    assert wrapper.read_ram().mode == INTRO
