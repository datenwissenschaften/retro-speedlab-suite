from pathlib import Path

import numpy as np

from retrospeedlab.engine.cartridge import load_cartridge
from retrospeedlab.engine.collection import GAMES_COLLECTION, cartridge_name
from retrospeedlab.engine.console import Console
from retrospeedlab.games.shared.pad import buttons_of
from retrospeedlab.games.shared.ram import set_triple
from retrospeedlab.games.speedrun.sumspire import (
    ACTION_TABLE,
    STAGE_CLASSES,
    MossSteps,
    SumspireMenu,
    SumspireRam,
    Wrapper,
)
from retrospeedlab.games.sumspire import cartridge
from retrospeedlab.games.sumspire.codes import CLEAR, DOOR, DYING, INTRO, PLAY
from retrospeedlab.games.sumspire.floors import TOWERS
from retrospeedlab.games.sumspire.layout import DOOR_OPEN, EATEN, FLOOR, LEVEL, MODE, POWER, RAM_SIZE
from retrospeedlab.games.sumspire.tuning import POWER_LIMIT
from retrospeedlab.search.environment.levels import level_map
from retrospeedlab.search.route.route_map import RouteMap
from tests.games.sumspire.helpers import powered_on, press, started

COLLECTION = GAMES_COLLECTION
SLUG = "sumspire"
NINE_BUTTONS = 9
START_SLOT = 3


def info(ram: bytes | bytearray) -> SumspireRam:
    return SumspireRam.from_ram(ram)


def test_the_engine_loads_the_cartridge() -> None:
    loaded = load_cartridge(COLLECTION, cartridge_name(COLLECTION, SLUG))

    assert loaded.TITLE == cartridge.TITLE


def test_the_wrapper_reads_the_console_ram(tmp_path: Path) -> None:
    console = Console(COLLECTION, cartridge_name(COLLECTION, SLUG), False)
    wrapper = Wrapper(console, RouteMap(tmp_path / "route.json"))
    console.step(np.array(buttons_of("START"), dtype=np.int8))

    assert wrapper.read_ram().mode == INTRO


def test_the_wrapper_lists_every_tower_as_a_level() -> None:
    levels = level_map(Wrapper.levels, Wrapper.state_classes)

    assert list(levels.values()) == [(stage.__name__,) for stage in STAGE_CLASSES]
    assert ACTION_TABLE.shape[2] == NINE_BUTTONS
    assert ACTION_TABLE[:, :, START_SLOT].any(axis=1).sum() == 1


def test_the_menu_hands_over_to_the_first_tower_after_start() -> None:
    ram = powered_on()
    menu = SumspireMenu()
    menu.reset(info(ram))
    assert menu.step(info(ram))[3] is None
    press(ram, "START", 1)

    assert menu.step(info(ram))[3] is MossSteps


def test_a_tower_rewards_swallowing_ends_on_death_and_hands_over_on_clear() -> None:
    ram = started()
    stage = MossSteps()
    stage.reset(info(ram))
    press(ram, "RIGHT", 30)
    reward, terminated, _, following = stage.step(info(ram))
    assert reward > 0 and not terminated and following is None

    ram[MODE] = DYING
    assert stage.step(info(ram))[1]

    ram[MODE], ram[LEVEL] = CLEAR, 1
    assert stage.step(info(ram))[3] is STAGE_CLASSES[1]


def test_the_ram_reports_position_lives_and_dynamics() -> None:
    ram = started()
    ram[EATEN] = 2
    state = info(ram)
    position = state.position()

    assert position is not None and state.remaining_lives() == 3 and state.level() == 0
    assert state.describe()["power"] == 3
    assert len(state.dynamics()) == 4 and state.dynamics()[-1] == 2


def test_a_floor_past_the_last_floor_of_its_tower_is_no_floor_and_still_scores() -> None:
    ram = bytearray(RAM_SIZE)
    ram[MODE], ram[LEVEL], ram[FLOOR] = PLAY, 0, len(TOWERS[0].floors)

    assert info(ram).current_floor() is None
    assert info(ram).progress() >= 0


def test_swallowing_the_warden_scores_more_than_any_power_and_the_door_most() -> None:
    ram = started()
    before = info(ram).progress()
    set_triple(ram, POWER, POWER_LIMIT)
    powered = info(ram).progress()
    ram[DOOR_OPEN] = 1
    opened = info(ram).progress()
    ram[MODE] = DOOR

    assert before < powered < opened < info(ram).progress()
