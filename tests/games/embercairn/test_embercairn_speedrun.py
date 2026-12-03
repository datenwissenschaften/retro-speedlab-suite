import random
from pathlib import Path

import numpy as np

from retrospeedlab.engine.collection import GAMES_COLLECTION, cartridge_name
from retrospeedlab.engine.console import Console
from retrospeedlab.games.embercairn import cartridge
from retrospeedlab.games.embercairn.codes import CLEAR, DEFEAT, INTRO, PICK, PLAY, SNUFF
from retrospeedlab.games.embercairn.harm import hero_point, hurt
from retrospeedlab.games.embercairn.layout import BOSS_HP, CARRIED, HERO_X, MODE, NIGHT
from retrospeedlab.games.embercairn.motion import put
from retrospeedlab.games.embercairn.nights import NIGHTS
from retrospeedlab.games.shared.pad import buttons_of
from retrospeedlab.games.speedrun.embercairn import (
    ACTION_TABLE,
    LEVEL_NAMES,
    STAGE_CLASSES,
    BrackenFell,
    EmbercairnMenu,
    EmbercairnRam,
    Wrapper,
)
from retrospeedlab.search.environment.levels import level_map
from retrospeedlab.search.environment.wrapper import lost_life
from retrospeedlab.search.ram import viewed
from retrospeedlab.search.route.route_map import RouteMap
from tests.games.embercairn.helpers import full_run, playing, powered_on, press

COLLECTION = GAMES_COLLECTION
NINE_BUTTONS = 9
START_SLOT = 3
NOISE_SAMPLES = 400
NOISE_SEED = 13
WORLD_MODES = (PLAY, PICK, SNUFF, CLEAR, DEFEAT)
FILLS = (0x00, 0xFF)


def info(ram: bytes | bytearray) -> EmbercairnRam:
    return EmbercairnRam.from_ram(ram)


def test_the_wrapper_maps_every_night_to_a_stage() -> None:
    mapped = level_map(Wrapper.levels, Wrapper.state_classes)

    assert list(mapped) == list(LEVEL_NAMES)
    assert list(mapped.values()) == [(stage.__name__,) for stage in STAGE_CLASSES]
    assert len(STAGE_CLASSES) == len(NIGHTS)
    assert ACTION_TABLE.shape[2] == NINE_BUTTONS


def test_one_action_presses_start() -> None:
    assert ACTION_TABLE[:, :, START_SLOT].any(axis=1).sum() == 1


def test_the_menu_hands_over_to_the_first_night() -> None:
    ram = powered_on(False)
    menu = EmbercairnMenu()
    menu.reset(info(ram))
    assert menu.step(info(ram))[3] is None
    press(ram, "START", 1)

    assert menu.step(info(ram))[3] is BrackenFell


def test_a_stage_ends_on_a_snuff_and_hands_over_on_a_cleared_night() -> None:
    ram = playing()
    stage = BrackenFell()
    stage.reset(info(ram))
    ram[MODE] = SNUFF
    assert stage.step(info(ram))[1]

    ram[MODE], ram[NIGHT] = INTRO, 1
    assert stage.step(info(ram))[3] is STAGE_CLASSES[1]


def test_progress_grows_with_embers_carried_banked_and_boss_damage() -> None:
    plan = NIGHTS[0]
    ram = playing()
    before = info(ram).progress()
    ram[CARRIED] = 2
    carried = info(ram).progress()
    put(ram, HERO_X, *plan.hearth)
    press(ram, "", 1)
    banked = info(ram).progress()

    assert before < carried < banked
    ram[CARRIED] = plan.quota
    press(ram, "", 1)
    called = info(ram).progress()
    ram[BOSS_HP] -= 3
    assert info(ram).progress() > called


def test_progress_never_goes_negative_and_climbs_along_the_full_route() -> None:
    frames = full_run()
    readings = [info(ram).progress() for ram in frames[::25]]

    assert min(readings) >= 0 and max(readings) > 0
    cleared = [info(ram).progress() for ram, after in zip(frames, frames[1:]) if after[MODE] == CLEAR != ram[MODE]]
    assert len(cleared) == len(NIGHTS) - 1


def test_the_ram_reports_position_level_and_story_values() -> None:
    reading = info(playing())

    assert reading.playing() and not reading.failed() and not reading.finished()
    assert reading.position() is not None and reading.level() == 0 and reading.remaining_lives() is None
    shown = viewed(EmbercairnRam.shown_fields(), dict(reading.describe()))
    assert shown == {"Night": 1, "Warmth": 5, "Embers carried": 0, "Embers banked": 0, "Boss": 0}
    assert len(reading.dynamics()) == 4


def test_losing_warmth_is_not_a_lost_life() -> None:
    ram = playing()
    before = info(ram)
    x, y = hero_point(ram)
    hurt(ram, x + 4, y)

    assert not lost_life(before.remaining_lives(), info(ram)) and not info(ram).failed()


def test_any_memory_reads_without_crashing() -> None:
    noise = random.Random(NOISE_SEED)
    samples = [bytearray(noise.randbytes(cartridge.RAM_SIZE)) for _ in range(NOISE_SAMPLES)]
    samples += [bytearray([fill]) * cartridge.RAM_SIZE for fill in FILLS]
    for sample, ram in enumerate(samples):
        ram[MODE] = WORLD_MODES[sample % len(WORLD_MODES)]
        ram[NIGHT] = sample % (len(NIGHTS) + 2) if sample < NOISE_SAMPLES else ram[NIGHT]
        reading = info(ram)
        reading.progress()
        reading.position()
        reading.describe()
        reading.dynamics()


def test_the_wrapper_reads_the_console_ram(tmp_path: Path) -> None:
    console = Console(COLLECTION, cartridge_name(COLLECTION, "embercairn"), False)
    wrapper = Wrapper(console, RouteMap(tmp_path / "route.json"))
    console.step(np.array(buttons_of("START"), dtype=np.int8))

    assert wrapper.read_ram().mode == INTRO
