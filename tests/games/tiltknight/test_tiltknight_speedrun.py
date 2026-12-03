import random
from pathlib import Path

import numpy as np

from retrospeedlab.engine.collection import GAMES_COLLECTION, cartridge_name
from retrospeedlab.engine.console import Console
from retrospeedlab.games.shared.pad import buttons_of
from retrospeedlab.games.speedrun.tiltknight import (
    ACTION_TABLE,
    ACTIONS,
    FRAMES_PER_DECISION,
    STAGE_CLASSES,
    RootCellarFloor,
    TiltknightMenu,
    TiltknightRam,
    Wrapper,
)
from retrospeedlab.games.tiltknight import cartridge
from retrospeedlab.games.tiltknight.ball import place_ball
from retrospeedlab.games.tiltknight.codes import DROP, INTRO, LIFT, OVER, PLAY, PLUNGE
from retrospeedlab.games.tiltknight.layout import FLOOR, LIT, MODE, TOP_FLOOR
from retrospeedlab.games.tiltknight.stage import campaign_playfield
from retrospeedlab.games.tiltknight.tables import BELFRY_FLOOR
from retrospeedlab.search.environment.levels import level_map
from retrospeedlab.search.ram import viewed
from retrospeedlab.search.route.route_map import RouteMap
from tests.games.tiltknight.helpers import full_run, press, until_play

COLLECTION = GAMES_COLLECTION
NINE_BUTTONS = 9
START_SLOT = 3
FLOOR_NAMES = ["Root Cellar", "Scullery", "Armory", "Map Library", "Clock Loft", "Rookery", "The Belfry"]
NOISE_SAMPLES = 600
NOISE_SEED = 22
NOISE_MODES = (INTRO, PLUNGE, PLAY, LIFT, DROP)
FIRST_SHIELDS = campaign_playfield(0).targets


def info(ram: bytes | bytearray) -> TiltknightRam:
    return TiltknightRam.from_ram(ram)


def plunged() -> bytearray:
    ram = bytearray(cartridge.RAM_SIZE)
    cartridge.reset(ram, False)
    press(ram, "START", 1)
    press(ram, "DOWN", 40)
    press(ram, "", 1)
    return until_play(ram)


def test_the_wrapper_maps_every_floor_to_a_stage() -> None:
    mapped = level_map(Wrapper.levels, Wrapper.state_classes)

    assert list(mapped) == FLOOR_NAMES
    assert list(mapped.values()) == [(stage.__name__,) for stage in STAGE_CLASSES]
    assert ACTION_TABLE.shape == (len(ACTIONS), FRAMES_PER_DECISION, NINE_BUTTONS)


def test_one_action_presses_start() -> None:
    assert ACTION_TABLE[:, :, START_SLOT].any(axis=1).sum() == 1


def test_the_menu_hands_over_to_the_root_cellar() -> None:
    ram = bytearray(cartridge.RAM_SIZE)
    cartridge.reset(ram, False)
    menu = TiltknightMenu()
    menu.reset(info(ram))
    assert menu.step(info(ram))[3] is None
    press(ram, "START", 1)

    assert menu.step(info(ram))[3] is RootCellarFloor


def test_a_stage_ends_on_a_drain_and_hands_over_on_the_next_floor() -> None:
    ram = plunged()
    stage = RootCellarFloor()
    stage.reset(info(ram))
    ram[MODE] = DROP
    assert stage.step(info(ram))[1]

    ram[MODE], ram[FLOOR], ram[TOP_FLOOR] = INTRO, 1, 1
    assert stage.step(info(ram))[3] is STAGE_CLASSES[1]


def test_progress_grows_with_every_shield_the_lift_call_and_every_floor() -> None:
    frames = [info(ram) for ram in full_run()]
    shields = [reading.done() for reading in frames if reading.floor == 0 and reading.mode == PLAY]
    floors = [reading.progress() for reading in frames if reading.mode == LIFT]

    assert shields[0] == 0 and shields[-1] == FIRST_SHIELDS + 1 and shields == sorted(shields)
    assert floors == sorted(floors) and floors[0] < floors[-1]


def test_progress_rewards_a_ball_closer_to_an_unlit_shield() -> None:
    ram = plunged()
    place_ball(ram, (122, 200), (0, 0))
    low = info(ram).progress()
    place_ball(ram, (150, 40), (0, 0))

    assert info(ram).progress() > low


def test_the_ram_reports_position_level_and_story_values() -> None:
    reading = info(plunged())

    assert reading.playing() and not reading.failed() and not reading.finished()
    assert reading.position() is not None and reading.level() == 0 and reading.remaining_lives() is None
    shown = viewed(TiltknightRam.shown_fields(), dict(reading.describe()))
    assert shown["Floor"] == 1 and shown["Shields lit"] == 0 and shown["Shields needed"] == FIRST_SHIELDS
    assert shown["Bell Tyrant"] == 0 and len(shown) == 6
    assert len(reading.dynamics()) == 3


def test_lit_shields_beyond_the_floor_count_are_ignored() -> None:
    ram = plunged()
    ram[LIT] = 0xFF

    assert info(ram).lit() == FIRST_SHIELDS and info(ram).goals()


def test_any_memory_reads_without_crashing() -> None:
    noise = random.Random(NOISE_SEED)
    for sample in range(NOISE_SAMPLES):
        ram = bytearray(noise.randbytes(cartridge.RAM_SIZE))
        if sample % 3 == 0:
            ram = bytearray(b"\xff" * cartridge.RAM_SIZE)
        ram[MODE] = NOISE_MODES[sample % len(NOISE_MODES)]
        ram[FLOOR] = sample % (BELFRY_FLOOR + 3)
        reading = info(ram)
        reading.progress()
        reading.position()
        reading.describe()
        reading.dynamics()
        reading.level()


def test_the_wrapper_reads_the_console_ram(tmp_path: Path) -> None:
    console = Console(COLLECTION, cartridge_name(COLLECTION, "tiltknight"), False)
    wrapper = Wrapper(console, RouteMap(tmp_path / "route.json"))
    console.step(np.array(buttons_of("START"), dtype=np.int8))

    assert wrapper.read_ram().mode == PLUNGE


def test_the_full_route_wins_from_power_on_without_a_drain() -> None:
    frames = full_run()

    assert cartridge.won(frames[-1]) and not any(cartridge.won(ram) for ram in frames[:-1])
    assert not any(ram[MODE] in (DROP, OVER) for ram in frames)
    assert max(ram[TOP_FLOOR] for ram in frames) == BELFRY_FLOOR
