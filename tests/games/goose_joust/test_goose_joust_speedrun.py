import random
from pathlib import Path

import numpy as np

from retrospeedlab.engine.collection import GAMES_COLLECTION, cartridge_name
from retrospeedlab.engine.console import Console
from retrospeedlab.games.goose_joust import cartridge
from retrospeedlab.games.goose_joust.arenas import LAST_ARENA
from retrospeedlab.games.goose_joust.codes import CLEAR, CROWN, INTRO, PLAY, TUMBLE
from retrospeedlab.games.goose_joust.layout import ARENA, EGG_KIND, EGGS, MODE
from retrospeedlab.games.goose_joust.queen import QUEEN_HP
from retrospeedlab.games.shared.pad import buttons_of
from retrospeedlab.games.speedrun.goose_joust import (
    ABOVE,
    ACTION_TABLE,
    ACTIONS,
    FRAMES_PER_DECISION,
    STAGE_CLASSES,
    GooseJoustMenu,
    GooseJoustRam,
    TheMillpond,
    Wrapper,
    eggs_in,
    place_of,
)
from retrospeedlab.search.environment.levels import level_map
from retrospeedlab.search.environment.wrapper import lost_life
from retrospeedlab.search.ram import viewed
from retrospeedlab.search.route.route_map import RouteMap
from tests.games.goose_joust.helpers import full_run, playing, press

COLLECTION = GAMES_COLLECTION
NINE_BUTTONS = 9
START_SLOT = 3
ARENA_NAMES = ["The Millpond", "The Belfry", "Windmill Hill", "Chimney Row", "The Floodgate", "Swan Keep"]
NOISE_SAMPLES = 600
NOISE_SEED = 19
NOISE_MODES = (INTRO, PLAY, CLEAR, TUMBLE, CROWN)


def info(ram: bytes | bytearray) -> GooseJoustRam:
    return GooseJoustRam.from_ram(ram)


def test_the_wrapper_maps_every_arena_to_a_stage() -> None:
    mapped = level_map(Wrapper.levels, Wrapper.state_classes)

    assert list(mapped) == ARENA_NAMES
    assert list(mapped.values()) == [(stage.__name__,) for stage in STAGE_CLASSES]
    assert ACTION_TABLE.shape == (len(ACTIONS), FRAMES_PER_DECISION, NINE_BUTTONS)


def test_one_action_presses_start() -> None:
    assert ACTION_TABLE[:, :, START_SLOT].any(axis=1).sum() == 1


def test_the_menu_hands_over_to_the_first_arena() -> None:
    ram = bytearray(cartridge.RAM_SIZE)
    cartridge.reset(ram, False)
    menu = GooseJoustMenu()
    menu.reset(info(ram))
    assert menu.step(info(ram))[3] is None
    press(ram, "START", 1)

    assert menu.step(info(ram))[3] is TheMillpond


def test_a_stage_ends_on_a_tumble_and_hands_over_on_the_next_arena() -> None:
    ram = playing()
    stage = TheMillpond()
    stage.reset(info(ram))
    ram[MODE] = TUMBLE
    assert stage.step(info(ram))[1]

    ram[MODE], ram[ARENA] = INTRO, 1
    assert stage.step(info(ram))[3] is STAGE_CLASSES[1]


def test_progress_grows_with_every_settled_rider_in_each_arena() -> None:
    for arena in range(LAST_ARENA):
        frames = [ram for ram in full_run() if ram[ARENA] == arena and ram[MODE] in (PLAY, CLEAR)]
        settled = [info(ram).settled for ram in frames if ram[MODE] == PLAY]
        assert settled[-1] > settled[0], arena
        assert info(frames[0]).progress() < info(frames[-1]).progress(), arena


def test_progress_counts_the_queens_lost_hearts() -> None:
    frames = [ram for ram in full_run() if ram[ARENA] == LAST_ARENA and ram[MODE] == PLAY]
    dealt = [info(ram).queen_dealt() for ram in frames]

    assert dealt[0] == 0 and max(dealt) == QUEEN_HP - 1
    assert info(frames[0]).progress() < info(frames[-1]).progress()


def test_swan_keep_aims_above_the_queen_even_with_an_egg_on_the_field() -> None:
    ram = bytearray(next(ram for ram in full_run() if ram[ARENA] == LAST_ARENA and ram[MODE] == PLAY))
    ram[EGGS + EGG_KIND] = 1
    reading = info(ram)
    queen_x, queen_y = place_of(reading.queen, 0)

    assert eggs_in(reading.eggs) and reading.target() == (queen_x, queen_y - ABOVE)


def test_the_ram_reports_position_level_lives_and_story_values() -> None:
    reading = info(playing())

    assert reading.playing() and not reading.failed() and not reading.finished()
    assert reading.position() is not None and reading.level() == 0 and reading.remaining_lives() == 3
    shown = viewed(GooseJoustRam.shown_fields(), dict(reading.describe()))
    assert shown == {"Arena": 1, "Lives": 3, "Score": 0, "Unseated": 0, "Eggs": 0, "Queen": 0}
    assert len(shown) <= 6 and len(reading.dynamics()) == 4


def test_only_a_real_life_counts_as_a_lost_life() -> None:
    frames = full_run()
    lost = [
        index
        for index, (before, after) in enumerate(zip(frames, frames[1:]))
        if lost_life(info(before).remaining_lives(), info(after))
    ]
    tumbled = bytearray(frames[600])
    tumbled[MODE] = TUMBLE

    assert not lost and info(tumbled).failed()


def test_any_memory_reads_without_crashing() -> None:
    noise = random.Random(NOISE_SEED)
    for sample in range(NOISE_SAMPLES):
        ram = bytearray(noise.randbytes(cartridge.RAM_SIZE))
        if sample % 3 == 0:
            ram = bytearray(b"\xff" * cartridge.RAM_SIZE)
        ram[MODE] = NOISE_MODES[sample % len(NOISE_MODES)]
        ram[ARENA] = sample % (LAST_ARENA + 3)
        reading = info(ram)
        reading.progress()
        reading.position()
        reading.describe()
        reading.dynamics()
        reading.remaining_lives()


def test_the_wrapper_reads_the_console_ram(tmp_path: Path) -> None:
    console = Console(COLLECTION, cartridge_name(COLLECTION, "goose_joust"), False)
    wrapper = Wrapper(console, RouteMap(tmp_path / "route.json"))
    console.step(np.array(buttons_of("START"), dtype=np.int8))

    assert wrapper.read_ram().mode == INTRO


def test_the_full_route_wins_from_power_on_without_a_tumble() -> None:
    frames = full_run()

    assert cartridge.won(frames[-1]) and not any(cartridge.won(ram) for ram in frames[:-1])
    assert not any(ram[MODE] == TUMBLE for ram in frames)
