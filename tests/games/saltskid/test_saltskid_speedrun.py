from pathlib import Path

import numpy as np

from retrospeedlab.engine.cartridge import load_cartridge
from retrospeedlab.engine.collection import GAMES_COLLECTION, cartridge_name
from retrospeedlab.engine.console import Console
from retrospeedlab.games.saltskid import cartridge
from retrospeedlab.games.saltskid.codes import COUNTDOWN, FINISH, INTRO, LOST, RACE
from retrospeedlab.games.saltskid.courses import COURSES
from retrospeedlab.games.saltskid.layout import LAP, LEVEL, MODE, MODE_TIMER, PLACE, RAM_SIZE, START_READY
from retrospeedlab.games.saltskid.tuning import START_WINDOW
from retrospeedlab.games.shared.pad import buttons_of
from retrospeedlab.games.speedrun.saltskid import (
    ACTION_TABLE,
    STAGE_CLASSES,
    BrineBasin,
    SaltskidMenu,
    SaltskidRam,
    Wrapper,
)
from retrospeedlab.search.environment.levels import level_map
from retrospeedlab.search.route.route_map import RouteMap
from tests.games.saltskid.helpers import powered_on, press, racing, until

COLLECTION = GAMES_COLLECTION
SLUG = "saltskid"
NINE_BUTTONS = 9
START_SLOT = 3
OUT_OF_RANGE = 0xFF
DYNAMICS_SIZE = 6


def info(ram: bytes | bytearray) -> SaltskidRam:
    return SaltskidRam.from_ram(ram)


def test_the_engine_loads_the_cartridge() -> None:
    loaded = load_cartridge(COLLECTION, cartridge_name(COLLECTION, SLUG))
    assert loaded.TITLE == cartridge.TITLE


def test_the_wrapper_reads_the_console_ram(tmp_path: Path) -> None:
    console = Console(COLLECTION, cartridge_name(COLLECTION, SLUG), False)
    wrapper = Wrapper(console, RouteMap(tmp_path / "route.json"))
    console.step(np.array(buttons_of("START"), dtype=np.int8))
    assert wrapper.read_ram().mode == INTRO


def test_the_wrapper_lists_every_course_as_a_level() -> None:
    levels = level_map(Wrapper.levels, Wrapper.state_classes)
    assert list(levels.values()) == [(stage.__name__,) for stage in STAGE_CLASSES]
    assert len(levels) == len(COURSES)
    assert ACTION_TABLE.shape[2] == NINE_BUTTONS
    assert ACTION_TABLE[:, :, START_SLOT].any(axis=1).sum() == 1


def test_the_menu_hands_over_to_the_first_course_after_start() -> None:
    ram = powered_on(False)
    menu = SaltskidMenu()
    menu.reset(info(ram))
    assert menu.step(info(ram))[3] is None
    press(ram, "START", 1)
    assert menu.step(info(ram))[3] is BrineBasin


def test_a_course_rewards_sailing_ends_when_outsailed_and_hands_over_on_a_win() -> None:
    ram = racing(0)
    stage = BrineBasin()
    stage.reset(info(ram))
    press(ram, "A", 60)
    reward, terminated, _, following = stage.step(info(ram))
    assert reward > 0 and not terminated and following is None

    ram[MODE] = LOST
    assert stage.step(info(ram))[1]

    ram[MODE], ram[LEVEL] = INTRO, 1
    assert stage.step(info(ram))[3] is STAGE_CLASSES[1]


def test_the_ram_reports_position_place_and_dynamics() -> None:
    state = info(racing(0))
    position = state.position()
    assert position is not None and position.area == 0 and not position.airborne
    assert state.describe()["place"] == len(COURSES[0].rivals) and state.level() == 0
    assert set(SaltskidRam.shown) <= {*state.describe(), "x", "y"}
    assert len(state.dynamics()) == DYNAMICS_SIZE


def test_out_of_range_memory_reads_no_course_and_never_crashes() -> None:
    ram = racing(0)
    ram[LEVEL], ram[LAP], ram[PLACE] = OUT_OF_RANGE, OUT_OF_RANGE, OUT_OF_RANGE
    state = info(ram)
    assert state.position() is None and state.progress() == 0
    assert state.describe()["race"] == OUT_OF_RANGE and state.dynamics()
    blank = info(bytes(RAM_SIZE))
    assert blank.position() is None and blank.progress() == 0


def test_progress_grows_along_the_track_and_peaks_at_the_finish() -> None:
    ram = racing(0)
    before = info(ram).progress()
    press(ram, "A", 90)
    sailed = info(ram).progress()
    ram[MODE] = FINISH
    assert ram[LAP] == 0 and before < sailed < info(ram).progress()
    ram[MODE] = RACE
    assert info(ram).progress() == sailed


def countdown_window() -> bytearray:
    ram = powered_on(False)
    press(ram, "START", 1)
    until(ram, COUNTDOWN)
    while ram[MODE_TIMER] > START_WINDOW:
        press(ram, "", 1)
    return ram


def test_the_dynamics_tell_an_armed_start_apart_in_the_countdown_window() -> None:
    armed, unarmed = countdown_window(), countdown_window()
    press(armed, "A", 1)
    press(unarmed, "", 1)
    assert armed[MODE] == COUNTDOWN and armed[MODE_TIMER] == unarmed[MODE_TIMER]
    assert armed[START_READY] and not unarmed[START_READY]
    assert info(armed).dynamics() != info(unarmed).dynamics()


def test_the_dynamics_tell_the_countdown_window_apart_from_its_start() -> None:
    ram = countdown_window()
    window = info(ram).dynamics()
    ram[MODE_TIMER] = OUT_OF_RANGE
    assert info(ram).dynamics() != window


def test_the_race_dynamics_ignore_the_mode_timer_and_the_start_flag() -> None:
    ram = racing(0)
    before = info(ram).dynamics()
    ram[MODE_TIMER] = START_WINDOW
    ram[START_READY] = 1
    assert info(ram).dynamics() == before
