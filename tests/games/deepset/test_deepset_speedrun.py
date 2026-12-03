from pathlib import Path

import numpy as np

from retrospeedlab.engine.collection import GAMES_COLLECTION, cartridge_name
from retrospeedlab.engine.console import Console
from retrospeedlab.games.deepset.codes import CLEAR, DYING, INTRO
from retrospeedlab.games.deepset.layout import DEPTH, MODE, PAVES
from retrospeedlab.games.deepset.tuning import TILE
from retrospeedlab.games.shared.pad import buttons_of
from retrospeedlab.games.speedrun.deepset import (
    ACTION_TABLE,
    ACTIONS,
    LEVEL_STAGES,
    STAGE_CLASSES,
    BrineWellsDeepStage,
    BrineWellsStage,
    DeepsetMenu,
    DeepsetRam,
    GlowwormGrottoStage,
    RootcellarStage,
    Wrapper,
)
from retrospeedlab.search.environment.levels import level_map
from retrospeedlab.search.ram import viewed
from retrospeedlab.search.route.route_map import RouteMap
from tests.games.deepset.helpers import dropped, playing_depth, powered_on, press

COLLECTION = GAMES_COLLECTION
NINE_BUTTONS = 9
START_SLOT = 3
STAGE_NAMES = [
    "Rootcellar",
    "Brine Wells",
    "Glowworm Grotto",
    "Furnace Vein",
    "Frost Throat",
    "Hollow Heart",
    "Grist Nest",
]


def deepset_ram(ram: bytes | bytearray) -> DeepsetRam:
    return DeepsetRam.from_ram(ram)


def test_the_wrapper_maps_every_depth_to_its_stages() -> None:
    mapped = level_map(Wrapper.levels, Wrapper.state_classes)

    assert list(mapped) == STAGE_NAMES
    assert list(mapped.values()) == [tuple(stage.__name__ for stage in stages) for stages in LEVEL_STAGES]
    assert Wrapper.state_classes[1:] == STAGE_CLASSES
    assert ACTION_TABLE.shape[2] == NINE_BUTTONS


def test_one_action_presses_start() -> None:
    assert ACTION_TABLE[:, :, START_SLOT].any(axis=1).sum() == 1


def test_dive_press_holds_b_and_presses_a_after_the_first_frame() -> None:
    dive_press = ACTION_TABLE[list(ACTIONS).index("dive press")]

    assert (dive_press == [buttons_of("B"), *[buttons_of("A+B")] * (len(dive_press) - 1)]).all()


def test_the_menu_hands_over_to_the_first_depth() -> None:
    ram = powered_on(False)
    menu = DeepsetMenu()
    menu.reset(deepset_ram(ram))
    assert menu.step(deepset_ram(ram))[3] is None
    press(ram, "START", 1)

    assert menu.step(deepset_ram(ram))[3] is RootcellarStage


def test_a_stage_rewards_progress_ends_on_death_and_hands_over_on_clear() -> None:
    ram = playing_depth(0)
    stage = RootcellarStage()
    stage.reset(deepset_ram(ram))
    ram[MODE] = DYING
    assert stage.step(deepset_ram(ram))[1]

    ram[MODE], ram[DEPTH] = CLEAR, 1
    assert stage.step(deepset_ram(ram))[3] is STAGE_CLASSES[1]


WELL_X = 15 * TILE


def stepped_band(ram: bytearray) -> type | None:
    stage = BrineWellsStage()
    stage.reset(deepset_ram(dropped(1, WELL_X, 0)))
    return stage.step(deepset_ram(ram))[3]


def test_the_brine_wells_split_at_the_well_exit_and_lead_on_to_the_grotto() -> None:
    assert RootcellarStage.following is BrineWellsStage
    assert BrineWellsStage.number == BrineWellsDeepStage.number == 1
    assert BrineWellsStage.following is BrineWellsDeepStage
    assert BrineWellsDeepStage.following is GlowwormGrottoStage


def test_the_well_band_clears_at_its_row_not_before() -> None:
    band = BrineWellsStage.band_row * TILE

    assert stepped_band(dropped(1, WELL_X, band - 1)) is None
    assert stepped_band(dropped(1, WELL_X, band)) is BrineWellsDeepStage


def test_the_well_band_clears_on_the_next_depth_but_not_in_its_intro_with_a_stale_y() -> None:
    ram = dropped(0, WELL_X, BrineWellsStage.band_row * TILE)
    ram[MODE], ram[DEPTH] = INTRO, 1
    assert stepped_band(ram) is None

    ram[MODE], ram[DEPTH] = CLEAR, 2
    assert stepped_band(ram) is BrineWellsDeepStage


def test_the_ram_reports_position_level_lives_and_progress() -> None:
    ram = playing_depth(0)
    press(ram, "", 30)
    info = deepset_ram(ram)

    assert info.playing() and not info.failed() and not info.finished()
    assert info.position() is not None and info.level() == 0
    assert info.progress() > 0
    assert info.remaining_lives() == 4
    assert len(info.dynamics()) == 3


def test_the_dynamics_ignore_the_run_pave_total() -> None:
    ram = playing_depth(0)
    before = deepset_ram(ram).dynamics()
    ram[PAVES] += 1

    assert deepset_ram(ram).dynamics() == before


def test_the_wrapper_reads_the_console_ram(tmp_path: Path) -> None:
    console = Console(COLLECTION, cartridge_name(COLLECTION, "deepset"), False)
    wrapper = Wrapper(console, RouteMap(tmp_path / "route.json"))
    console.step(np.array(buttons_of("START"), dtype=np.int8))

    assert wrapper.read_ram().mode == INTRO


def test_viewers_see_story_values_with_the_depth_counted_from_one() -> None:
    info = deepset_ram(playing_depth(0))
    seen = viewed(DeepsetRam.shown_fields(), {**info.describe(), "x": 0, "y": 0})

    assert seen["Depth"] == 1 and seen["Hearts"] == 4 and seen["Mortar"] == 8
    assert set(seen) == {"Depth", "Hearts", "Mortar", "Deaths", "Gristmother", "X", "Fallen"}


def test_the_intro_reports_no_position_and_no_progress_from_the_depth_before() -> None:
    ram = powered_on(False)
    press(ram, "START", 1)
    info = deepset_ram(ram)

    assert info.mode == INTRO and info.position() is None and info.progress() == 0
