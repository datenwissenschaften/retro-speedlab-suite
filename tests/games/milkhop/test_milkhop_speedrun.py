import random
from pathlib import Path

import numpy as np

from retrospeedlab.engine.collection import GAMES_COLLECTION, cartridge_name
from retrospeedlab.engine.console import Console
from retrospeedlab.games.milkhop import cartridge
from retrospeedlab.games.milkhop.codes import CLEAR, FINALE, INTRO, LOST, PLAY, SPILL, WET
from retrospeedlab.games.milkhop.districts import CAMPAIGN, FINALE_DISTRICT
from retrospeedlab.games.milkhop.girl import girl_px
from retrospeedlab.games.milkhop.layout import AIRBORNE, DELIVERED_COUNT, DISTRICT, ENDLESS, GIRL_ROW, GIRL_X, MODE
from retrospeedlab.games.milkhop.stage import current_district, order_column, order_row
from retrospeedlab.games.milkhop.traffic import footing, hits
from retrospeedlab.games.milkhop.tuning import TILE
from retrospeedlab.games.shared.pad import buttons_of
from retrospeedlab.games.speedrun.milkhop import (
    ACTION_TABLE,
    ACTIONS,
    FRAMES_PER_DECISION,
    STAGE_CLASSES,
    CreameryRow,
    MilkhopMenu,
    MilkhopRam,
    Wrapper,
)
from retrospeedlab.search.environment.levels import level_map
from retrospeedlab.search.environment.wrapper import lost_life
from retrospeedlab.search.ram import viewed
from retrospeedlab.search.route.route_map import RouteMap
from tests.games.milkhop.helpers import full_run, playing, press

COLLECTION = GAMES_COLLECTION
NINE_BUTTONS = 9
START_SLOT = 3
DISTRICT_NAMES = [
    "Creamery Row",
    "Tramline Bend",
    "Swan Reach",
    "Lockgate Walk",
    "Belltower Square",
    "Lantern Docks",
    "Market Drawbridge",
]
NOISE_SAMPLES = 600
NOISE_SEED = 21
NOISE_MODES = (INTRO, PLAY, CLEAR, LOST, SPILL)
SHORTEST_RUN = (4 * 60 + 30) * 60
LONGEST_RUN = (5 * 60 + 30) * 60


def info(ram: bytes | bytearray) -> MilkhopRam:
    return MilkhopRam.from_ram(ram)


def test_the_wrapper_maps_every_district_to_a_stage() -> None:
    mapped = level_map(Wrapper.levels, Wrapper.state_classes)

    assert list(mapped) == DISTRICT_NAMES
    assert list(mapped.values()) == [(stage.__name__,) for stage in STAGE_CLASSES]
    assert ACTION_TABLE.shape == (len(ACTIONS), FRAMES_PER_DECISION, NINE_BUTTONS)


def test_one_action_presses_start() -> None:
    assert ACTION_TABLE[:, :, START_SLOT].any(axis=1).sum() == 1


def test_the_menu_hands_over_to_the_first_district() -> None:
    ram = bytearray(cartridge.RAM_SIZE)
    cartridge.reset(ram, False)
    menu = MilkhopMenu()
    menu.reset(info(ram))
    assert menu.step(info(ram))[3] is None
    press(ram, "START", 1)

    assert menu.step(info(ram))[3] is CreameryRow


def test_a_stage_ends_on_a_mishap_and_hands_over_on_the_next_district() -> None:
    ram = playing()
    stage = CreameryRow()
    stage.reset(info(ram))
    ram[MODE] = LOST
    assert stage.step(info(ram))[1]

    ram[MODE], ram[DISTRICT] = INTRO, 1
    assert stage.step(info(ram))[3] is STAGE_CLASSES[1]


def test_progress_grows_with_every_bottle_and_every_district() -> None:
    frames = full_run()
    first = [ram for ram in frames if ram[DISTRICT] == 0 and ram[MODE] == PLAY]
    counts = [ram[DELIVERED_COUNT] for ram in first]
    progress = [info(ram).progress() for ram in first]
    jumps = [index for index in range(1, len(counts)) if counts[index] > counts[index - 1]]
    districts = [info(ram).progress() for ram in frames if ram[MODE] == CLEAR]

    assert len(jumps) == len(CAMPAIGN[0].orders) - 1
    assert all(progress[index] > progress[index - 1] for index in jumps)
    assert districts == sorted(districts) and districts[0] < districts[-1]


def test_progress_rewards_hopping_towards_the_door() -> None:
    ram = playing()
    here = info(ram).progress()
    press(ram, "UP", 1)

    assert info(ram).progress() > here


def test_the_ram_reports_position_level_lives_and_story_values() -> None:
    reading = info(playing())

    assert reading.playing() and not reading.failed() and not reading.finished()
    assert reading.position() is not None and reading.level() == 0 and reading.remaining_lives() == 3
    shown = viewed(MilkhopRam.shown_fields(), dict(reading.describe()))
    assert shown == {
        "District": 1,
        "Bottles delivered": 0,
        "Bottles to deliver": len(CAMPAIGN[0].orders),
        "Lives": 3,
        "Rows to the door": 12,
    }
    assert len(shown) <= 6 and len(reading.dynamics()) == 1


def test_only_a_mishap_counts_as_a_lost_life() -> None:
    frames = full_run()
    lost = [
        index
        for index, (before, after) in enumerate(zip(frames, frames[1:]))
        if lost_life(info(before).remaining_lives(), info(after))
    ]
    spilled = bytearray(frames[100])
    spilled[MODE] = SPILL

    assert not lost and info(spilled).failed()


def test_any_memory_reads_without_crashing() -> None:
    noise = random.Random(NOISE_SEED)
    for sample in range(NOISE_SAMPLES):
        ram = bytearray(noise.randbytes(cartridge.RAM_SIZE))
        if sample % 3 == 0:
            ram = bytearray(b"\xff" * cartridge.RAM_SIZE)
        ram[MODE] = NOISE_MODES[sample % len(NOISE_MODES)]
        ram[DISTRICT] = sample % (FINALE_DISTRICT + 3)
        ram[ENDLESS] = sample % 2 * noise.randrange(2)
        reading = info(ram)
        reading.progress()
        reading.position()
        reading.describe()
        reading.dynamics()
        reading.remaining_lives()


def test_the_wrapper_reads_the_console_ram(tmp_path: Path) -> None:
    console = Console(COLLECTION, cartridge_name(COLLECTION, "milkhop"), False)
    wrapper = Wrapper(console, RouteMap(tmp_path / "route.json"))
    console.step(np.array(buttons_of("START"), dtype=np.int8))

    assert wrapper.read_ram().mode == INTRO


def test_the_full_route_wins_from_power_on_in_about_five_minutes_without_a_mishap() -> None:
    frames = full_run()

    assert cartridge.won(frames[-1]) and not any(cartridge.won(ram) for ram in frames[:-1])
    assert not any(ram[MODE] in (LOST, SPILL) for ram in frames)
    assert SHORTEST_RUN <= len(frames) <= LONGEST_RUN


def test_the_full_route_stands_only_on_safe_ground_and_delivers_only_at_the_door() -> None:
    frames = full_run()
    for before, after in zip(frames, frames[1:]):
        if after[MODE] == PLAY and not after[AIRBORNE]:
            district, row, x = current_district(after), after[GIRL_ROW], girl_px(after)
            if district.lanes[row].kind in WET:
                assert footing(after, district, row, x)
            else:
                assert not hits(after, district, row, x)
        finished = before[MODE] == PLAY and after[MODE] in (CLEAR, FINALE)
        if after[DELIVERED_COUNT] > before[DELIVERED_COUNT] or finished:
            assert not after[AIRBORNE] and after[GIRL_ROW] == order_row(before)
            assert girl_px(after) == order_column(before) * TILE


def test_the_girl_never_moves_further_than_a_hop_in_one_frame() -> None:
    frames = full_run()
    for before, after in zip(frames, frames[1:]):
        if before[MODE] == PLAY and after[MODE] == PLAY and before[GIRL_ROW] == after[GIRL_ROW]:
            assert abs(girl_px(after) - girl_px(before)) <= TILE // 2, before[GIRL_X]
