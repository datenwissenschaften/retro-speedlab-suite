import random
from pathlib import Path

import numpy as np

from retrospeedlab.engine.collection import GAMES_COLLECTION, cartridge_name
from retrospeedlab.engine.console import Console
from retrospeedlab.games.quilt_night import cartridge
from retrospeedlab.games.quilt_night.codes import CLEAR, INTRO, LOST, PLAY, UNRAVEL
from retrospeedlab.games.quilt_night.layout import ENDLESS, LEVEL, MODE
from retrospeedlab.games.quilt_night.quilts import LAST_QUILT
from retrospeedlab.games.shared.pad import buttons_of
from retrospeedlab.games.speedrun.quilt_night import (
    ACTION_TABLE,
    ACTIONS,
    FRAMES_PER_DECISION,
    STAGE_CLASSES,
    LogCabin,
    QuiltNightMenu,
    QuiltNightRam,
    Wrapper,
)
from retrospeedlab.search.environment.levels import level_map
from retrospeedlab.search.environment.wrapper import lost_life
from retrospeedlab.search.ram import viewed
from retrospeedlab.search.route.route_map import RouteMap
from tests.games.quilt_night.helpers import booted, full_run, playing, press

COLLECTION = GAMES_COLLECTION
NINE_BUTTONS = 9
START_SLOT = 3
QUILT_NAMES = [
    "Log Cabin",
    "Flying Geese",
    "Nine Patch",
    "Drunkard's Path",
    "Cathedral Window",
    "Wedding Ring",
    "Lone Star",
]
NOISE_SAMPLES = 600
NOISE_SEED = 16
NOISE_MODES = (INTRO, PLAY, CLEAR, LOST, UNRAVEL)


def info(ram: bytes | bytearray) -> QuiltNightRam:
    return QuiltNightRam.from_ram(ram)


def test_the_wrapper_maps_every_quilt_to_a_stage() -> None:
    mapped = level_map(Wrapper.levels, Wrapper.state_classes)
    assert list(mapped) == QUILT_NAMES
    assert list(mapped.values()) == [(stage.__name__,) for stage in STAGE_CLASSES]
    assert ACTION_TABLE.shape == (len(ACTIONS), FRAMES_PER_DECISION, NINE_BUTTONS)


def test_one_action_presses_start() -> None:
    assert ACTION_TABLE[:, :, START_SLOT].any(axis=1).sum() == 1


def test_the_menu_hands_over_to_the_first_quilt() -> None:
    ram = booted(False)
    menu = QuiltNightMenu()
    menu.reset(info(ram))
    assert menu.step(info(ram))[3] is None
    press(ram, "START", 1)
    assert menu.step(info(ram))[3] is LogCabin


def test_a_stage_ends_on_a_mishap_and_hands_over_on_the_next_quilt() -> None:
    ram = playing(0)
    stage = LogCabin()
    stage.reset(info(ram))
    ram[MODE] = LOST
    assert stage.step(info(ram))[1]
    ram[MODE], ram[LEVEL] = INTRO, 1
    assert stage.step(info(ram))[3] is STAGE_CLASSES[1]


def test_progress_grows_with_every_stitch_and_every_quilt() -> None:
    frames = full_run()
    sewing = [info(ram).progress() for ram in frames if ram[LEVEL] == 0 and ram[MODE] == PLAY]
    quilts = [info(ram).progress() for ram in frames if ram[MODE] == CLEAR]
    sewn = [info(ram).sewn() for ram in frames if ram[LEVEL] == 0 and ram[MODE] == PLAY]
    assert sewn == sorted(sewn) and sewn[0] < sewn[-1] and sewing[0] < sewing[-1]
    assert quilts == sorted(quilts) and quilts[0] < quilts[-1]


def test_the_ram_reports_position_level_lives_and_story_values() -> None:
    reading = info(playing(0))
    assert reading.playing() and not reading.failed() and not reading.finished()
    assert reading.position() is not None and reading.level() == 0 and reading.remaining_lives() == 3
    shown = viewed(QuiltNightRam.shown_fields(), dict(reading.describe()))
    assert shown == {"Quilt": 1, "Sewn %": 0, "Goal %": 75, "Thimbles": 3, "Thread out": 0}
    assert reading.dynamics() == (0, 0)


def test_only_a_mishap_counts_as_a_lost_life() -> None:
    frames = full_run()
    lost = [
        index
        for index, (before, after) in enumerate(zip(frames, frames[1:]))
        if lost_life(info(before).remaining_lives(), info(after))
    ]
    assert not lost


def test_any_memory_reads_without_crashing() -> None:
    noise = random.Random(NOISE_SEED)
    for sample in range(NOISE_SAMPLES):
        ram = bytearray(noise.randbytes(cartridge.RAM_SIZE))
        if sample % 3 == 0:
            ram = bytearray(b"\xff" * cartridge.RAM_SIZE)
        ram[MODE] = NOISE_MODES[sample % len(NOISE_MODES)]
        ram[LEVEL] = sample % (LAST_QUILT + 3)
        ram[ENDLESS] = sample % 2 * noise.randrange(2)
        reading = info(ram)
        reading.progress()
        reading.position()
        reading.describe()
        reading.dynamics()
        reading.remaining_lives()


def test_the_wrapper_reads_the_console_ram(tmp_path: Path) -> None:
    console = Console(COLLECTION, cartridge_name(COLLECTION, "quilt_night"), False)
    wrapper = Wrapper(console, RouteMap(tmp_path / "route.json"))
    console.step(np.array(buttons_of("START"), dtype=np.int8))
    assert wrapper.read_ram().mode == INTRO
