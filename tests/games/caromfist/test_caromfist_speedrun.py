import random
from pathlib import Path

import numpy as np

from retrospeedlab.engine.collection import GAMES_COLLECTION, cartridge_name
from retrospeedlab.engine.console import Console
from retrospeedlab.games.caromfist import cartridge
from retrospeedlab.games.caromfist.codes import CLEAR, DOWN, INTRO, PLAY, WRECKED
from retrospeedlab.games.caromfist.districts import BOSS_LOCK, DISTRICTS, LAST_DISTRICT
from retrospeedlab.games.caromfist.layout import (
    BOSS_HP,
    BOSS_X,
    BOSS_Y,
    DISTRICT,
    ENGAGED,
    HEALTH,
    HERO_X,
    HERO_Y,
    LOCK,
    MODE,
)
from retrospeedlab.games.caromfist.tuning import FULL_HEALTH
from retrospeedlab.games.shared.pad import buttons_of
from retrospeedlab.games.speedrun.caromfist import (
    ACTION_TABLE,
    ACTIONS,
    BOSS_SPACING,
    FRAMES_PER_DECISION,
    STAGE_CLASSES,
    CaromfistMenu,
    CaromfistRam,
    NetloftRow,
    Wrapper,
)
from retrospeedlab.search.environment.levels import level_map
from retrospeedlab.search.environment.wrapper import lost_life
from retrospeedlab.search.ram import viewed
from retrospeedlab.search.route.route_map import RouteMap
from tests.games.caromfist.helpers import full_run, playing, press

COLLECTION = GAMES_COLLECTION
NINE_BUTTONS = 9
START_SLOT = 3
DISTRICT_NAMES = ["Netloft Row", "Ropewalk", "Brine Market", "Rivet Drydock", "Lamp Quay", "Harbor Office"]
NOISE_SAMPLES = 600
NOISE_SEED = 17
NOISE_MODES = (INTRO, PLAY, CLEAR, DOWN)
BOSS_SPOT = 100
BOSS_LANE = 80


def info(ram: bytes | bytearray) -> CaromfistRam:
    return CaromfistRam.from_ram(ram)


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
    menu = CaromfistMenu()
    menu.reset(info(ram))
    assert menu.step(info(ram))[3] is None
    press(ram, "START", 1)

    assert menu.step(info(ram))[3] is NetloftRow


def test_a_stage_ends_on_a_lost_life_and_hands_over_on_the_next_district() -> None:
    ram = playing()
    stage = NetloftRow()
    stage.reset(info(ram))
    ram[MODE] = DOWN
    assert stage.step(info(ram))[1]

    ram[MODE], ram[DISTRICT] = INTRO, 1
    assert stage.step(info(ram))[3] is STAGE_CLASSES[1]


def test_progress_grows_through_every_lock_of_a_district() -> None:
    frames = [ram for ram in full_run() if ram[DISTRICT] == 0 and ram[MODE] in (PLAY, CLEAR)]
    playing_frames = [ram for ram in frames if ram[MODE] == PLAY]
    locks = range(BOSS_LOCK + 1)
    per_lock = [max(info(ram).progress() for ram in playing_frames if ram[LOCK] == lock) for lock in locks]
    walking = [info(ram).progress() for ram in frames if ram[LOCK] == 0 and not ram[ENGAGED]]

    assert per_lock == sorted(per_lock) and len(set(per_lock)) == len(per_lock)
    assert walking == sorted(walking) and walking[0] < walking[-1]
    assert info(frames[-1]).progress() > per_lock[-1]


def boss_fight(district: int, boss_hp: int, health: int) -> CaromfistRam:
    ram = bytearray(cartridge.RAM_SIZE)
    ram[MODE], ram[DISTRICT], ram[LOCK], ram[ENGAGED] = PLAY, district, BOSS_LOCK, 1
    ram[BOSS_HP], ram[HEALTH], ram[BOSS_Y], ram[HERO_Y] = boss_hp, health, BOSS_LANE, BOSS_LANE
    ram[BOSS_X : BOSS_X + 2] = BOSS_SPOT.to_bytes(2, "little")
    ram[HERO_X : HERO_X + 2] = (BOSS_SPOT + BOSS_SPACING).to_bytes(2, "little")
    return info(ram)


def test_a_nearly_beaten_boss_stays_below_the_district_clear() -> None:
    for district in range(LAST_DISTRICT + 1):
        cleared = bytearray(cartridge.RAM_SIZE)
        cleared[MODE], cleared[DISTRICT] = CLEAR, district

        assert boss_fight(district, 1, FULL_HEALTH).progress() < info(cleared).progress()


def test_one_boss_hit_outweighs_one_lost_health_point() -> None:
    for district in range(LAST_DISTRICT + 1):
        boss_health = DISTRICTS[district].boss.health

        assert (
            boss_fight(district, boss_health - 1, FULL_HEALTH - 1).progress()
            > boss_fight(district, boss_health, FULL_HEALTH).progress()
        )


def test_the_ram_reports_position_level_lives_and_story_values() -> None:
    reading = info(playing())

    assert reading.playing() and not reading.failed() and not reading.finished()
    assert reading.position() is not None and reading.level() == 0 and reading.remaining_lives() == 3
    shown = viewed(CaromfistRam.shown_fields(), dict(reading.describe()))
    assert shown == {
        "District": 1,
        "Arena lock": 1,
        "Lives": 3,
        "Health": 8,
        "Foes left": 0,
        "Best carom": 0,
        "Boss": 0,
    }
    assert len(reading.dynamics()) == 4


def test_only_a_real_life_counts_as_a_lost_life() -> None:
    frames = full_run()
    lost = [
        index
        for index, (before, after) in enumerate(zip(frames, frames[1:]))
        if lost_life(info(before).remaining_lives(), info(after))
    ]
    wrecked = bytearray(frames[200])
    wrecked[MODE] = WRECKED

    assert not lost and info(wrecked).failed()


def test_any_memory_reads_without_crashing() -> None:
    noise = random.Random(NOISE_SEED)
    for sample in range(NOISE_SAMPLES):
        ram = bytearray(noise.randbytes(cartridge.RAM_SIZE))
        if sample % 3 == 0:
            ram = bytearray(b"\xff" * cartridge.RAM_SIZE)
        ram[MODE] = NOISE_MODES[sample % len(NOISE_MODES)]
        ram[DISTRICT] = sample % (LAST_DISTRICT + 3)
        reading = info(ram)
        reading.progress()
        reading.position()
        reading.describe()
        reading.dynamics()
        reading.remaining_lives()


def test_the_wrapper_reads_the_console_ram(tmp_path: Path) -> None:
    console = Console(COLLECTION, cartridge_name(COLLECTION, "caromfist"), False)
    wrapper = Wrapper(console, RouteMap(tmp_path / "route.json"))
    console.step(np.array(buttons_of("START"), dtype=np.int8))

    assert wrapper.read_ram().mode == INTRO


def test_the_full_route_wins_from_power_on_without_losing_a_life() -> None:
    frames = full_run()

    assert cartridge.won(frames[-1]) and not any(cartridge.won(ram) for ram in frames[:-1])
    assert not any(ram[MODE] in (DOWN, WRECKED) for ram in frames)
