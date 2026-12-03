import random
from pathlib import Path

import numpy as np

from retrospeedlab.engine.cartridge import load_cartridge
from retrospeedlab.engine.collection import GAMES_COLLECTION, cartridge_name
from retrospeedlab.engine.console import Console
from retrospeedlab.games.scarabogey import cartridge
from retrospeedlab.games.scarabogey.codes import AIM, BUST, INTRO, ROLL, SPLASH, SUNK
from retrospeedlab.games.scarabogey.course import GARDENS
from retrospeedlab.games.scarabogey.layout import ENDLESS, GARDEN, HEADING, HOLE, MODE, POWER, RAM_SIZE, STROKES
from retrospeedlab.games.scarabogey.tuning import BUST_OVER_PAR
from retrospeedlab.games.shared.pad import buttons_of
from retrospeedlab.games.speedrun.scarabogey import (
    ACTION_TABLE,
    GARDEN_STAGES,
    GRAVEL_WALK,
    HOLE_PROGRESS,
    POWER_BANDS,
    STAGE_CLASSES,
    SUNKEN_GROTTO,
    CompostHeap,
    GravelGorge,
    GravelWalk,
    HerbTerrace,
    HoleStage,
    MossyLawn,
    ScarabogeyMenu,
    ScarabogeyRam,
    Wrapper,
)
from retrospeedlab.search.environment.levels import level_map
from retrospeedlab.search.route.route_map import RouteMap
from tests.games.scarabogey.helpers import full_run, powered_on, press, teed

COLLECTION = GAMES_COLLECTION
SLUG = "scarabogey"
NINE_BUTTONS = 9
START_SLOT = 3
OUT_OF_RANGE = 0xFF
RANDOM_MEMORIES = 200
QUARTER_TURN = 64
STRONG_METER_FRAMES = 36
ROLL_FRAMES = 60


def info(ram: bytes | bytearray) -> ScarabogeyRam:
    return ScarabogeyRam.from_ram(ram)


def read_everything(state: ScarabogeyRam) -> None:
    state.describe()
    state.position()
    state.progress()
    state.dynamics()
    state.level()
    state.failed()
    state.finished()


def test_the_engine_loads_the_cartridge() -> None:
    loaded = load_cartridge(COLLECTION, cartridge_name(COLLECTION, SLUG))
    assert loaded.TITLE == cartridge.TITLE


def test_the_wrapper_reads_the_console_ram(tmp_path: Path) -> None:
    console = Console(COLLECTION, cartridge_name(COLLECTION, SLUG), False)
    wrapper = Wrapper(console, RouteMap(tmp_path / "route.json"))
    console.step(np.array(buttons_of("START"), dtype=np.int8))
    assert wrapper.read_ram().mode == INTRO


def test_the_wrapper_lists_every_garden_as_a_level_of_its_stages() -> None:
    levels = level_map(Wrapper.levels, Wrapper.state_classes)
    assert list(levels) == [garden.name.title() for garden in GARDENS]
    assert list(levels.values()) == [tuple(stage.__name__ for stage in stages) for stages in GARDEN_STAGES]
    assert Wrapper.state_classes[1:] == STAGE_CLASSES
    assert ACTION_TABLE.shape[2] == NINE_BUTTONS
    assert ACTION_TABLE[:, :, START_SLOT].any(axis=1).sum() == 1


def test_the_menu_hands_over_to_the_first_garden_after_start() -> None:
    ram = powered_on(False)
    menu = ScarabogeyMenu()
    menu.reset(info(ram))
    assert menu.step(info(ram))[3] is None
    press(ram, "START", 1)
    assert menu.step(info(ram))[3] is MossyLawn


def test_a_garden_rewards_rolling_closer_ends_on_a_bust_and_hands_over() -> None:
    ram = teed(0, 0)
    stage = MossyLawn()
    stage.reset(info(ram))
    press(ram, "A", 1)
    press(ram, "", STRONG_METER_FRAMES)
    press(ram, "A", 1)
    press(ram, "", ROLL_FRAMES)
    reward, terminated, _, following = stage.step(info(ram))
    assert reward > 0 and not terminated and following is None
    ram[MODE] = BUST
    assert stage.step(info(ram))[1]
    ram[MODE], ram[GARDEN] = INTRO, 1
    assert stage.step(info(ram))[3] is STAGE_CLASSES[1]


def test_the_unbeaten_gardens_have_one_stage_per_hole_entered_by_the_garden_name() -> None:
    assert HerbTerrace.following is GravelWalk and GRAVEL_WALK[0] is GravelWalk
    for garden, stages in ((GARDENS[4], GRAVEL_WALK), (GARDENS[5], SUNKEN_GROTTO)):
        assert [stage.hole for stage in stages] == list(range(len(garden.holes)))
        assert all(stage.number == GARDENS.index(garden) for stage in stages)
        assert stages[0].__name__ == garden.name.title().replace(" ", "")
        assert [stage.__name__ for stage in stages[1:]] == [
            hole.name.title().replace(" ", "") for hole in garden.holes[1:]
        ]
        assert [stage.following for stage in stages[:-1]] == list(stages[1:])
    assert GravelGorge.following is SUNKEN_GROTTO[0] and SUNKEN_GROTTO[-1].following is CompostHeap


def stepped(stage: HoleStage, garden: int, hole: int) -> type | None:
    ram = teed(stage.number, stage.hole)
    stage.reset(info(ram))
    ram[GARDEN], ram[HOLE] = garden, hole
    return stage.step(info(ram))[3]


def test_a_hole_stage_clears_once_the_next_hole_or_garden_is_teed() -> None:
    for stage in (*GRAVEL_WALK, *SUNKEN_GROTTO):
        assert stepped(stage(), stage.number, stage.hole) is None
    assert stepped(GravelWalk(), 4, 1) is GRAVEL_WALK[1]
    assert stepped(GRAVEL_WALK[3](), 4, 4) is GRAVEL_WALK[4]
    assert stepped(GravelGorge(), 5, 0) is SUNKEN_GROTTO[0]
    assert stepped(SUNKEN_GROTTO[-1](), 6, 0) is CompostHeap


def test_a_hole_stage_rewards_from_the_progress_it_starts_with() -> None:
    ram = teed(4, 2)
    stage = GRAVEL_WALK[2]()
    stage.reset(info(ram))
    assert stage.step(info(ram))[0] == 0
    ram[MODE] = SUNK
    assert stage.step(info(ram))[0] > 0


def test_the_ram_reports_position_and_dynamics() -> None:
    state = info(teed(0, 1))
    position = state.position()
    assert position is not None and position.area == 1 and not position.airborne
    assert state.describe()["par"] == GARDENS[0].holes[1].par and state.level() == 0
    assert set(ScarabogeyRam.shown) <= {*state.describe(), "x", "y"}
    assert len(state.dynamics()) == 6


def test_the_dynamics_keep_the_strokes_apart() -> None:
    ram = teed(0, 1)
    fresh = info(ram).dynamics()
    ram[STROKES] = 1
    assert info(ram).dynamics() != fresh and info(ram).dynamics()[-1] == 1


def swung(ram: bytearray, mode: int, heading: int, power: int) -> tuple[int, ...]:
    ram[MODE], ram[HEADING], ram[POWER] = mode, heading, power
    return info(ram).dynamics()


def test_rolling_balls_share_one_key_whatever_their_heading_and_power() -> None:
    ram = teed(0, 1)
    for mode in (ROLL, SPLASH):
        assert swung(ram, mode, 0, 0) == swung(ram, mode, QUARTER_TURN, POWER_BANDS * 3)
        assert len(swung(ram, mode, 0, 0)) == len(swung(ram, AIM, 0, 0))


def test_aiming_balls_keep_their_heading_and_power_apart() -> None:
    ram = teed(0, 1)
    assert swung(ram, AIM, 0, 0) != swung(ram, AIM, QUARTER_TURN, 0)
    assert swung(ram, AIM, 0, 0) != swung(ram, AIM, 0, POWER_BANDS * 3)


def test_every_stroke_spent_costs_progress_at_the_same_lie() -> None:
    hole = 1
    ram = teed(0, hole)
    fresh = info(ram).progress()
    ram[STROKES] = 1
    assert hole * HOLE_PROGRESS < info(ram).progress() < fresh


def test_progress_in_play_never_drops_below_the_hole_reached() -> None:
    garden, hole = 4, 2
    ram = teed(garden, hole)
    for strokes in range(GARDENS[garden].holes[hole].par + BUST_OVER_PAR + 1):
        ram[STROKES] = strokes
        assert info(ram).progress() >= hole * HOLE_PROGRESS


def test_progress_grows_toward_the_cup_and_jumps_on_a_sink() -> None:
    run = full_run()
    sinks = [index for index, ram in enumerate(run) if ram[MODE] == SUNK and run[index - 1][MODE] == ROLL]
    first = sinks[0]
    start = next(index for index, ram in enumerate(run) if info(ram).in_play())
    assert info(run[start]).progress() < info(run[first - 5]).progress() < info(run[first]).progress()
    second_tee = next(index for index in range(first, len(run)) if info(run[index]).in_play())
    assert info(run[second_tee]).progress() > info(run[first]).progress()


def test_a_roll_on_the_last_stroke_gets_no_closeness_credit() -> None:
    garden, hole = 4, 2
    ram = teed(garden, hole)
    limit = GARDENS[garden].holes[hole].par + BUST_OVER_PAR
    ram[STROKES] = limit - 1
    press(ram, "A", 1)
    press(ram, "", 8)
    press(ram, "A", 1)
    press(ram, "", 10)
    assert ram[MODE] == ROLL and ram[STROKES] == limit
    assert info(ram).progress() == hole * HOLE_PROGRESS
    ram[STROKES] = limit - 1
    assert info(ram).progress() > hole * HOLE_PROGRESS


def test_a_splash_scores_the_lie_not_the_water() -> None:
    ram = teed(2, 0)
    lie = info(ram).progress()
    ram[MODE] = SPLASH
    assert info(ram).progress() == lie


def test_out_of_range_memory_reads_nothing_and_never_crashes() -> None:
    ram = teed(0, 0)
    ram[GARDEN], ram[HOLE] = OUT_OF_RANGE, OUT_OF_RANGE
    state = info(ram)
    assert state.position() is None and state.progress() == 0 and state.dynamics()
    blank = info(bytes(RAM_SIZE))
    assert blank.position() is None and blank.progress() == 0
    full = info(bytes([OUT_OF_RANGE]) * RAM_SIZE)
    read_everything(full)
    assert full.position() is None and full.progress() == 0
    endless = teed(0, 0)
    endless[ENDLESS] = 1
    assert info(endless).position() is None and info(endless).progress() == 0


def test_random_memory_never_crashes_the_reader() -> None:
    noise = random.Random(14)
    for _ in range(RANDOM_MEMORIES):
        ram = bytearray(noise.randrange(256) for _ in range(RAM_SIZE))
        ram[MODE] = noise.choice((ROLL, SPLASH, SUNK, noise.randrange(256)))
        ram[GARDEN], ram[HOLE] = noise.randrange(len(GARDENS) + 1), noise.randrange(4)
        read_everything(info(ram))
