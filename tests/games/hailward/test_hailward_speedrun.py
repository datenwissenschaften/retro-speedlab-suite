import random
from pathlib import Path

import numpy as np

from retrospeedlab.engine.collection import GAMES_COLLECTION, cartridge_name
from retrospeedlab.engine.console import Console
from retrospeedlab.games.hailward import cartridge
from retrospeedlab.games.hailward.codes import CLEAR, INTRO, LOST, PLAY
from retrospeedlab.games.hailward.layout import HOME, LIGHT_MASK, MODE, WAVE
from retrospeedlab.games.hailward.waves import WAVES
from retrospeedlab.games.shared.pad import buttons_of
from retrospeedlab.games.speedrun.hailward import (
    ACTION_TABLE,
    ACTIONS,
    FRAMES_PER_DECISION,
    LEVEL_NAMES,
    STAGE_CLASSES,
    GullhavenNight,
    HailwardMenu,
    HailwardRam,
    Wrapper,
)
from retrospeedlab.search.environment.levels import level_map
from retrospeedlab.search.ram import viewed
from retrospeedlab.search.route.route_map import RouteMap
from tests.games.hailward.helpers import booted, full_run, playing, press

COLLECTION = GAMES_COLLECTION
NINE_BUTTONS = 9
START_SLOT = 3
NOISE_SAMPLES = 600
NOISE_SEED = 15
NOISE_MODES = (INTRO, PLAY, CLEAR, LOST)


def info(ram: bytes | bytearray) -> HailwardRam:
    return HailwardRam.from_ram(ram)


def test_the_wrapper_maps_every_night_to_a_stage() -> None:
    mapped = level_map(Wrapper.levels, Wrapper.state_classes)

    assert (
        list(mapped)
        == list(LEVEL_NAMES)
        == ["Gullhaven", "The Needles", "Saltcombe", "Murk Sound", "Floe Gate", "Thunder Shelf", "The Hailcrown"]
    )
    assert list(mapped.values()) == [(stage.__name__,) for stage in STAGE_CLASSES]
    assert ACTION_TABLE.shape == (len(ACTIONS), FRAMES_PER_DECISION, NINE_BUTTONS)


def test_one_action_presses_start() -> None:
    assert ACTION_TABLE[:, :, START_SLOT].any(axis=1).sum() == 1


def test_the_menu_hands_over_to_the_first_night() -> None:
    ram = booted(False)
    menu = HailwardMenu()
    menu.reset(info(ram))
    assert menu.step(info(ram))[3] is None
    press(ram, "START", 1)

    assert menu.step(info(ram))[3] is GullhavenNight


def test_a_stage_ends_on_a_dark_village_and_hands_over_on_the_next_night() -> None:
    ram = playing(0)
    stage = GullhavenNight()
    stage.reset(info(ram))
    ram[MODE] = LOST
    assert stage.step(info(ram))[1]

    ram[MODE], ram[WAVE] = INTRO, 1
    assert stage.step(info(ram))[3] is STAGE_CLASSES[1]


def test_progress_grows_with_every_boat_home() -> None:
    frames = full_run()
    homes = [info(ram) for ram in frames if ram[WAVE] == 0 and ram[MODE] == PLAY]
    first = [reading.progress() for reading in homes if reading.home == 0]
    later = [reading.progress() for reading in homes if reading.home == WAVES[0].fleet.quota - 1]

    assert max(first) < min(later)


def test_a_dark_window_costs_progress() -> None:
    ram = playing(1)
    lit = info(ram).progress()
    ram[LIGHT_MASK] >>= 1

    assert info(ram).progress() < lit


def test_the_ram_reports_position_level_and_story_values() -> None:
    reading = info(playing(0))

    assert reading.playing() and not reading.failed() and not reading.finished()
    assert reading.position() is not None and reading.level() == 0 and reading.remaining_lives() is None
    shown = viewed(HailwardRam.shown_fields(), dict(reading.describe()))
    assert shown == {"Night": 1, "Boats home": 0, "Village lights": 8, "Flash charge": 0, "Crown melted": 0}
    assert len(reading.dynamics()) == 2


def test_any_memory_reads_without_crashing() -> None:
    noise = random.Random(NOISE_SEED)
    for sample in range(NOISE_SAMPLES):
        ram = bytearray(noise.randbytes(cartridge.RAM_SIZE))
        if sample % 3 == 0:
            ram = bytearray(b"\xff" * cartridge.RAM_SIZE)
        ram[MODE] = NOISE_MODES[sample % len(NOISE_MODES)]
        ram[WAVE] = sample % (len(WAVES) + 2)
        ram[HOME] = sample % 256
        reading = info(ram)
        reading.progress()
        reading.position()
        reading.describe()
        reading.dynamics()


def test_the_wrapper_reads_the_console_ram(tmp_path: Path) -> None:
    console = Console(COLLECTION, cartridge_name(COLLECTION, "hailward"), False)
    wrapper = Wrapper(console, RouteMap(tmp_path / "route.json"))
    console.step(np.array(buttons_of("START"), dtype=np.int8))

    assert wrapper.read_ram().mode == INTRO


def test_the_full_route_wins_from_power_on_in_five_minutes() -> None:
    frames = full_run()

    assert cartridge.won(frames[-1]) and not any(cartridge.won(ram) for ram in frames[:-1])
    assert not any(ram[MODE] == LOST for ram in frames)
    assert 270 * 60 <= len(frames) <= 330 * 60
