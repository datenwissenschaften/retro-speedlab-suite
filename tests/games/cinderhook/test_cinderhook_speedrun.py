from pathlib import Path

import numpy as np

from retrospeedlab.engine.collection import GAMES_COLLECTION, cartridge_name
from retrospeedlab.engine.console import Console
from retrospeedlab.games.cinderhook.boss import MAX_HP
from retrospeedlab.games.cinderhook.codes import CLEAR, DYING, INTRO
from retrospeedlab.games.cinderhook.layout import BOSS_HP, MODE, STAGE
from retrospeedlab.games.cinderhook.stages import BOSS_STAGE
from retrospeedlab.games.shared.pad import buttons_of
from retrospeedlab.games.speedrun.cinderhook import (
    ACTION_TABLE,
    STAGE_CLASSES,
    CinderhookMenu,
    CinderhookRam,
    KilnRoofs,
    Wrapper,
)
from retrospeedlab.search.environment.levels import level_map
from retrospeedlab.search.route.route_map import RouteMap
from tests.games.cinderhook.helpers import playing, powered_on, press, staged

COLLECTION = GAMES_COLLECTION
NINE_BUTTONS = 9
START_SLOT = 3


def cinderhook_ram(ram: bytes | bytearray) -> CinderhookRam:
    return CinderhookRam.from_ram(ram)


def test_the_wrapper_maps_every_stage() -> None:
    mapped = level_map(Wrapper.levels, Wrapper.state_classes)

    assert list(mapped) == [
        "Kiln Roofs",
        "Lantern Lane",
        "Gutterworks",
        "Bellows Yard",
        "Storm Belfry",
        "Douser Spire",
    ]
    assert list(mapped.values()) == [(stage.__name__,) for stage in STAGE_CLASSES]
    assert ACTION_TABLE.shape[2] == NINE_BUTTONS


def test_one_action_presses_start() -> None:
    assert ACTION_TABLE[:, :, START_SLOT].any(axis=1).sum() == 1


def test_the_menu_hands_over_to_the_first_stage() -> None:
    ram = powered_on()
    menu = CinderhookMenu()
    menu.reset(cinderhook_ram(ram))
    assert menu.step(cinderhook_ram(ram))[3] is None
    press(ram, "START", 1)

    assert menu.step(cinderhook_ram(ram))[3] is KilnRoofs


def test_a_stage_rewards_progress_ends_on_death_and_hands_over_on_clear() -> None:
    ram = playing()
    stage = KilnRoofs()
    stage.reset(cinderhook_ram(ram))
    press(ram, "RIGHT", 30)
    assert stage.step(cinderhook_ram(ram))[0] > 0
    ram[MODE] = DYING
    assert stage.step(cinderhook_ram(ram))[1]

    ram[MODE], ram[STAGE] = CLEAR, 1
    assert stage.step(cinderhook_ram(ram))[3] is STAGE_CLASSES[1]


def test_the_ram_reports_position_level_and_progress() -> None:
    info = cinderhook_ram(playing())

    assert info.playing() and not info.failed() and not info.finished()
    assert info.position() is not None and info.level() == 0
    assert info.progress() > 0
    assert info.remaining_lives() is None
    assert len(info.dynamics()) == 3


def test_boss_progress_counts_hits() -> None:
    ram = staged(BOSS_STAGE)
    untouched = cinderhook_ram(ram).progress()
    ram[BOSS_HP] = MAX_HP - 2

    assert cinderhook_ram(ram).progress() > untouched


def test_the_wrapper_reads_the_console_ram(tmp_path: Path) -> None:
    console = Console(COLLECTION, cartridge_name(COLLECTION, "cinderhook"), False)
    wrapper = Wrapper(console, RouteMap(tmp_path / "route.json"))
    console.step(np.array(buttons_of("START"), dtype=np.int8))

    assert wrapper.read_ram().mode == INTRO
