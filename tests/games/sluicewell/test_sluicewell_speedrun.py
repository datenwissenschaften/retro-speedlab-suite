import random
from pathlib import Path

import numpy as np

from retrospeedlab.engine.collection import GAMES_COLLECTION, cartridge_name
from retrospeedlab.engine.console import Console
from retrospeedlab.games.shared.pad import buttons_of
from retrospeedlab.games.sluicewell.codes import CLEAR, INTRO, JAM
from retrospeedlab.games.sluicewell.layout import LOCK, MODE, RAM_SIZE
from retrospeedlab.games.sluicewell.locks import LOCKS
from retrospeedlab.games.speedrun.sluicewell import (
    ACTION_TABLE,
    ACTIONS,
    FRAMES_PER_PLACEMENT,
    STAGE_CLASSES,
    MillraceLock,
    SluicewellMenu,
    SluicewellRam,
    Wrapper,
)
from retrospeedlab.search.environment.levels import level_map
from retrospeedlab.search.ram import viewed
from retrospeedlab.search.route.route_map import RouteMap
from tests.games.sluicewell.helpers import booted, full_run, playing, press, tap

COLLECTION = GAMES_COLLECTION
NINE_BUTTONS = 9
START_SLOT = 3
UP_SLOT = 4
LOCK_NAMES = ["Millrace", "Reedgate", "Tannery", "Old Weir", "Heron Cut", "Flood Gate"]
FUZZ_ROUNDS = 2000
FUZZ_SEED = 10


def info(ram: bytes | bytearray) -> SluicewellRam:
    return SluicewellRam.from_ram(ram)


def test_the_wrapper_maps_every_lock_to_a_stage() -> None:
    mapped = level_map(Wrapper.levels, Wrapper.state_classes)

    assert list(mapped) == LOCK_NAMES
    assert list(mapped.values()) == [(stage.__name__,) for stage in STAGE_CLASSES]
    assert ACTION_TABLE.shape == (len(ACTIONS), FRAMES_PER_PLACEMENT, NINE_BUTTONS)


def test_one_action_presses_start_and_every_other_action_plunges_once() -> None:
    starts = ACTION_TABLE[:, :, START_SLOT].any(axis=1)
    plunges = ACTION_TABLE[:, :, UP_SLOT].sum(axis=1)

    assert starts.sum() == 1
    assert all(plunges[index] == (0 if starts[index] else 1) for index in range(len(ACTIONS)))
    assert not ACTION_TABLE[:, -1, :].any()


def test_the_menu_hands_over_to_the_first_lock() -> None:
    ram = booted(False)
    menu = SluicewellMenu()
    menu.reset(info(ram))
    assert menu.step(info(ram))[3] is None
    press(ram, "START", 1)

    assert menu.step(info(ram))[3] is MillraceLock


def test_a_stage_ends_on_a_jam_and_hands_over_once_the_next_lock_begins() -> None:
    ram = playing()
    stage = MillraceLock()
    stage.reset(info(ram))
    ram[MODE] = JAM
    assert stage.step(info(ram))[1]

    ram[MODE] = CLEAR
    assert stage.step(info(ram))[3] is None
    ram[MODE], ram[LOCK] = INTRO, 1
    assert stage.step(info(ram))[3] is STAGE_CLASSES[1]


def test_progress_grows_with_every_cleared_row() -> None:
    frames = full_run()
    readings = [info(ram) for ram in frames]
    rows = [(reading.lock, reading.rows) for reading in readings if reading.in_lock()]
    first_row = next(index for index, reading in enumerate(readings) if reading.rows == 1)

    assert info(frames[first_row]).progress() > info(frames[first_row - 1]).progress()
    assert rows == sorted(rows)


def test_the_ram_reports_position_level_and_story_values() -> None:
    ram = playing()
    tap(ram, "UP")
    reading = info(ram)

    assert reading.playing() and not reading.failed() and not reading.finished()
    assert reading.position() is not None and reading.level() == 0
    shown = viewed(SluicewellRam.shown_fields(), dict(reading.describe()))
    assert shown["Lock"] == 1 and shown["Quota"] == LOCKS[0].quota and shown["Rows"] == 0
    assert set(shown) == {"Lock", "Rows", "Quota", "Water", "Stack", "Holes"}
    assert len(reading.dynamics()) == 1


def test_the_reader_never_reads_out_of_range() -> None:
    generator = random.Random(FUZZ_SEED)
    for _ in range(FUZZ_ROUNDS):
        reading = info(bytes(generator.randrange(256) for _ in range(RAM_SIZE)))
        reading.describe()
        reading.position()
        reading.progress()
        reading.dynamics()
        reading.level()
    for ram in full_run():
        reading = info(ram)
        reading.describe()
        reading.position()
        reading.progress()


def test_the_wrapper_reads_the_console_ram(tmp_path: Path) -> None:
    console = Console(COLLECTION, cartridge_name(COLLECTION, "sluicewell"), False)
    wrapper = Wrapper(console, RouteMap(tmp_path / "route.json"))
    console.step(np.array(buttons_of("START"), dtype=np.int8))

    assert wrapper.read_ram().mode == INTRO
