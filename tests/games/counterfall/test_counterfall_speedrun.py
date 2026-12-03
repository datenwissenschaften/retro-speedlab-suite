from pathlib import Path

import numpy as np

from retrospeedlab.engine.collection import GAMES_COLLECTION, cartridge_name
from retrospeedlab.engine.console import Console
from retrospeedlab.games.counterfall.boss import MAX_HP
from retrospeedlab.games.counterfall.codes import CLEAR, DYING, INTRO
from retrospeedlab.games.counterfall.layout import AREA, BELLS_RUNG, BOSS_HP, MODE, ROOM, ROOMS_SEEN
from retrospeedlab.games.counterfall.world_map import BOSS_ROOM, FINAL_AREA
from retrospeedlab.games.shared.pad import buttons_of
from retrospeedlab.games.shared.ram import set_word
from retrospeedlab.games.speedrun.counterfall import (
    ACTION_TABLE,
    STAGE_CLASSES,
    CounterfallMenu,
    CounterfallRam,
    SumpCellars,
    Wrapper,
)
from retrospeedlab.search.environment.levels import level_map
from retrospeedlab.search.route.route_map import RouteMap
from tests.games.counterfall.helpers import playing, powered_on, press

COLLECTION = GAMES_COLLECTION
NINE_BUTTONS = 9
START_SLOT = 3


def counterfall_ram(ram: bytes | bytearray) -> CounterfallRam:
    return CounterfallRam.from_ram(ram)


def test_the_wrapper_maps_every_area_to_a_stage() -> None:
    mapped = level_map(Wrapper.levels, Wrapper.state_classes)

    assert list(mapped) == ["Sump Cellars", "Ballast Yard", "Belt Mills", "Grinder Halls", "Glass Flues", "The Crown"]
    assert list(mapped.values()) == [(stage.__name__,) for stage in STAGE_CLASSES]
    assert ACTION_TABLE.shape[2] == NINE_BUTTONS


def test_one_action_presses_start() -> None:
    assert ACTION_TABLE[:, :, START_SLOT].any(axis=1).sum() == 1


def test_the_menu_hands_over_to_the_first_area() -> None:
    ram = powered_on()
    menu = CounterfallMenu()
    menu.reset(counterfall_ram(ram))
    assert menu.step(counterfall_ram(ram))[3] is None
    press(ram, "START", 1)

    assert menu.step(counterfall_ram(ram))[3] is SumpCellars


def test_a_stage_rewards_progress_ends_on_death_and_hands_over_on_clear() -> None:
    ram = playing()
    stage = SumpCellars()
    stage.reset(counterfall_ram(ram))
    ram[MODE] = DYING
    assert stage.step(counterfall_ram(ram))[1]

    ram[MODE], ram[AREA] = CLEAR, 1
    assert stage.step(counterfall_ram(ram))[3] is STAGE_CLASSES[1]


def test_the_ram_reports_position_level_and_progress() -> None:
    info = counterfall_ram(playing())

    assert info.playing() and not info.failed() and not info.finished()
    assert info.position() is not None and info.level() == 0
    assert info.progress() > 0
    assert info.remaining_lives() is None
    assert len(info.dynamics()) == 4


def test_progress_rises_into_the_boss_room_and_with_every_boss_hit() -> None:
    ram = playing()
    ram[AREA], ram[ROOM], ram[BELLS_RUNG] = FINAL_AREA, BOSS_ROOM - 1, 0b111
    set_word(ram, ROOMS_SEEN, (1 << BOSS_ROOM) - 1)
    before = counterfall_ram(ram).progress()
    ram[ROOM], ram[BELLS_RUNG], ram[BOSS_HP] = BOSS_ROOM, 0, MAX_HP
    set_word(ram, ROOMS_SEEN, (1 << BOSS_ROOM + 1) - 1)
    progress = [counterfall_ram(ram).progress()]
    while ram[BOSS_HP]:
        ram[BOSS_HP] -= 1
        progress.append(counterfall_ram(ram).progress())

    assert [before, *progress] == sorted(set([before, *progress]))


def test_the_wrapper_reads_the_console_ram(tmp_path: Path) -> None:
    console = Console(COLLECTION, cartridge_name(COLLECTION, "counterfall"), False)
    wrapper = Wrapper(console, RouteMap(tmp_path / "route.json"))
    console.step(np.array(buttons_of("START"), dtype=np.int8))

    assert wrapper.read_ram().mode == INTRO
