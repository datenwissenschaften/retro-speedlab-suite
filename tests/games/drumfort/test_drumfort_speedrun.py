from pathlib import Path

import numpy as np

from retrospeedlab.engine.collection import GAMES_COLLECTION, cartridge_name
from retrospeedlab.engine.console import Console
from retrospeedlab.games.drumfort import layout as at
from retrospeedlab.games.drumfort.codes import DEFEATED, INTRO, WIN
from retrospeedlab.games.drumfort.stages import FINAL_LEVEL
from retrospeedlab.games.shared.clock import FRAMES_PER_SECOND, SECONDS_PER_MINUTE
from retrospeedlab.games.shared.pad import BUTTON_NAMES, buttons_of
from retrospeedlab.games.shared.ram import triple
from retrospeedlab.games.speedrun.drumfort import (
    ACTION_TABLE,
    STAGE_CLASSES,
    BrassMeadow,
    DrumfortMenu,
    DrumfortRam,
    Wrapper,
)
from retrospeedlab.games.speedrun.routes import load_route
from retrospeedlab.search.environment.levels import level_map
from retrospeedlab.search.route.route_map import RouteMap
from tests.games.drumfort.bench import COLLECTION, FULL_RUN, powered_on, press, replay, replayed
from tests.games.drumfort.preview import full_run

MINUTE = FRAMES_PER_SECOND * SECONDS_PER_MINUTE
SHORTEST_RUN, LONGEST_RUN = 9 * MINUTE // 2, 11 * MINUTE // 2
EARLY, LATER = 400, 900


def test_the_wrapper_lists_every_stage_as_a_level() -> None:
    levels = level_map(Wrapper.levels, Wrapper.state_classes)
    assert list(levels.values()) == [(stage.__name__,) for stage in STAGE_CLASSES]


def test_the_action_tables_hold_whole_presses() -> None:
    start = BUTTON_NAMES.index("START")
    assert ACTION_TABLE.shape[2] == len(BUTTON_NAMES)
    assert ACTION_TABLE[:, :, start].any()


def test_the_menu_hands_over_to_stage_one_after_start() -> None:
    ram = powered_on()
    menu = DrumfortMenu()
    menu.reset(DrumfortRam.from_ram(ram))
    assert menu.step(DrumfortRam.from_ram(ram))[3] is None
    press(ram, "START", 1)
    assert menu.step(DrumfortRam.from_ram(ram))[3] is BrassMeadow


def test_progress_grows_along_the_full_run() -> None:
    early = DrumfortRam.from_ram(replayed(FULL_RUN, EARLY))
    later = DrumfortRam.from_ram(replayed(FULL_RUN, LATER))
    assert early.level() == later.level() == 0
    assert later.progress() > early.progress()
    assert later.position() is not None and later.remaining_lives() == later.locks


def test_the_full_run_fells_ferrox_in_about_five_minutes() -> None:
    modes: set[int] = set()
    last = b""
    for ram in replay(FULL_RUN):
        modes.add(ram[at.MODE])
        last = ram
    assert DEFEATED in modes
    assert last[at.MODE] == WIN and last[at.LEVEL] == FINAL_LEVEL
    assert SHORTEST_RUN <= triple(last, at.TIMER) <= LONGEST_RUN


def test_the_pilot_flies_the_committed_route() -> None:
    assert full_run() == load_route(FULL_RUN)


def test_the_wrapper_reads_the_console_ram(tmp_path: Path) -> None:
    console = Console(COLLECTION, cartridge_name(GAMES_COLLECTION, "drumfort"), False)
    wrapper = Wrapper(console, RouteMap(tmp_path / "route.json"))
    console.step(np.array(buttons_of("START"), dtype=np.int8))
    assert wrapper.read_ram().mode == INTRO
