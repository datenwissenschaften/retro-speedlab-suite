import random
from pathlib import Path

import numpy as np

from retrospeedlab.engine.collection import GAMES_COLLECTION, cartridge_name
from retrospeedlab.engine.console import Console
from retrospeedlab.games.fusehop import cartridge
from retrospeedlab.games.fusehop.codes import CLEAR, COLLAPSE, FINALE, INTRO, LANDING, LIFT, LOST, PLAY, SPIKES
from retrospeedlab.games.fusehop.grid import kind
from retrospeedlab.games.fusehop.hero import hero_tile
from retrospeedlab.games.fusehop.layout import AIRBORNE, CHAMBER, HERO_X, HERO_Y, MINE, MODE
from retrospeedlab.games.fusehop.mines import LAST_MINE
from retrospeedlab.games.fusehop.tuning import COLUMNS, TILE
from retrospeedlab.games.shared.pad import buttons_of
from retrospeedlab.games.speedrun.fusehop import (
    ACTION_TABLE,
    ACTIONS,
    FRAMES_PER_DECISION,
    STAGE_CLASSES,
    FusehopMenu,
    FusehopRam,
    OchreDrift,
    Wrapper,
)
from retrospeedlab.search.environment.levels import level_map
from retrospeedlab.search.environment.wrapper import lost_life
from retrospeedlab.search.ram import viewed
from retrospeedlab.search.route.route_map import RouteMap
from tests.games.fusehop.helpers import arena, full_run, playing, press

COLLECTION = GAMES_COLLECTION
NINE_BUTTONS = 9
START_SLOT = 3
MINE_NAMES = ["Ochre Drift", "Saltpan Gallery", "Cinder Shaft", "Glowmoss Seam", "Brine Works", "Borer's Deep"]
NOISE_SAMPLES = 600
NOISE_SEED = 20
NOISE_MODES = (INTRO, PLAY, CLEAR, LOST)
BODY_REACH = 6
STANDING = LANDING | {SPIKES}
BURN_FRAMES = 40


def info(ram: bytes | bytearray) -> FusehopRam:
    return FusehopRam.from_ram(ram)


def test_the_wrapper_maps_every_mine_to_a_stage() -> None:
    mapped = level_map(Wrapper.levels, Wrapper.state_classes)

    assert list(mapped) == MINE_NAMES
    assert list(mapped.values()) == [(stage.__name__,) for stage in STAGE_CLASSES]
    assert ACTION_TABLE.shape == (len(ACTIONS), FRAMES_PER_DECISION, NINE_BUTTONS)


def test_one_action_presses_start() -> None:
    assert ACTION_TABLE[:, :, START_SLOT].any(axis=1).sum() == 1


def test_the_menu_hands_over_to_the_first_mine() -> None:
    ram = bytearray(cartridge.RAM_SIZE)
    cartridge.reset(ram, False)
    menu = FusehopMenu()
    menu.reset(info(ram))
    assert menu.step(info(ram))[3] is None
    press(ram, "START", 1)

    assert menu.step(info(ram))[3] is OchreDrift


def test_a_stage_ends_on_a_fall_and_hands_over_on_the_next_mine() -> None:
    ram = playing()
    stage = OchreDrift()
    stage.reset(info(ram))
    ram[MODE] = LOST
    assert stage.step(info(ram))[1]

    ram[MODE], ram[MINE] = INTRO, 1
    assert stage.step(info(ram))[3] is STAGE_CLASSES[1]


def test_progress_grows_with_every_pin_and_every_chamber() -> None:
    frames = full_run()
    first = [ram for ram in frames if ram[MINE] == 0 and ram[CHAMBER] == 0 and ram[MODE] == PLAY]
    pins = [info(ram).pins() for ram in first]
    progress = [info(ram).progress() for ram in first]
    drops = [index for index in range(1, len(pins)) if pins[index] < pins[index - 1]]
    clears = [info(ram).progress() for ram in frames if ram[MINE] == 0 and ram[MODE] == CLEAR]

    assert drops and all(progress[index] > progress[index - 1] for index in drops)
    assert progress[-1] > progress[0] and clears[0] < clears[-1]


def test_progress_rewards_walking_toward_the_next_pin() -> None:
    ram = playing()
    here = info(ram).progress()
    press(ram, "DOWN", 16)

    assert info(ram).progress() > here


def test_the_ram_reports_position_level_lives_and_story_values() -> None:
    reading = info(playing())

    assert reading.playing() and not reading.failed() and not reading.finished()
    assert reading.position() is not None and reading.level() == 0 and reading.remaining_lives() == 3
    shown = viewed(FusehopRam.shown_fields(), dict(reading.describe()))
    assert shown == {"Mine": 1, "Chamber": 1, "Lives": 3, "Pins left": 3, "Jars": 1, "Borer armor": 0}
    assert len(FusehopRam.shown) <= 6 and len(reading.dynamics()) == 5


def test_only_a_fall_counts_as_a_lost_life() -> None:
    frames = full_run()
    lost = [
        index
        for index, (before, after) in enumerate(zip(frames, frames[1:]))
        if lost_life(info(before).remaining_lives(), info(after))
    ]
    caved = bytearray(frames[100])
    caved[MODE] = COLLAPSE

    assert not lost and info(caved).failed()


def test_any_memory_reads_without_crashing() -> None:
    noise = random.Random(NOISE_SEED)
    for sample in range(NOISE_SAMPLES):
        ram = bytearray(noise.randbytes(cartridge.RAM_SIZE))
        if sample % 3 == 0:
            ram = bytearray(b"\xff" * cartridge.RAM_SIZE)
        ram[MODE] = NOISE_MODES[sample % len(NOISE_MODES)]
        ram[MINE] = sample % (LAST_MINE + 3)
        ram[CHAMBER] = sample % 5
        if sample % 2:
            ram[HERO_X], ram[HERO_Y] = noise.randrange(240), noise.randrange(208)
        reading = info(ram)
        reading.progress()
        reading.position()
        reading.describe()
        reading.dynamics()
        reading.remaining_lives()


def test_the_wrapper_reads_the_console_ram(tmp_path: Path) -> None:
    console = Console(COLLECTION, cartridge_name(COLLECTION, "fusehop"), False)
    wrapper = Wrapper(console, RouteMap(tmp_path / "route.json"))
    console.step(np.array(buttons_of("START"), dtype=np.int8))

    assert wrapper.read_ram().mode == INTRO


def test_the_full_route_wins_from_power_on_without_a_fall() -> None:
    frames = full_run()

    assert cartridge.won(frames[-1]) and not any(cartridge.won(ram) for ram in frames[:-1])
    assert not any(ram[MODE] in (LOST, COLLAPSE) for ram in frames)


def corner_tiles(ram: bytes) -> set[int]:
    return {
        (ram[HERO_Y] + dy) // TILE * COLUMNS + (ram[HERO_X] + dx) // TILE
        for dx in (-BODY_REACH, BODY_REACH)
        for dy in (-BODY_REACH, BODY_REACH)
    }


def test_the_full_route_never_clips_and_leaves_only_by_the_freed_lift() -> None:
    frames = full_run()
    for before, after in zip(frames, frames[1:]):
        if after[MODE] == PLAY and not after[AIRBORNE]:
            assert all(kind(after, tile) in STANDING for tile in corner_tiles(after))
        if before[MODE] == PLAY and after[MODE] == CLEAR:
            assert kind(after, hero_tile(after)) == LIFT
        if before[MODE] == PLAY and after[MODE] == FINALE:
            assert after[MINE] == LAST_MINE


def test_progress_keeps_growing_while_a_jar_burns_beside_a_crate() -> None:
    ram = arena(("###############", "#S.%.........L#", *("###############",) * 11))
    press(ram, "RIGHT", 8)
    press(ram, "RIGHT+A", 1)
    readings: list[int] = []
    for _ in range(BURN_FRAMES):
        press(ram, "", 1)
        readings.append(info(ram).progress())

    assert all(later > earlier for earlier, later in zip(readings, readings[1:]))
