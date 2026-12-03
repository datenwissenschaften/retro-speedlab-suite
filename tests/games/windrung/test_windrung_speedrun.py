import random
from pathlib import Path

import numpy as np

from retrospeedlab.engine.collection import GAMES_COLLECTION, cartridge_name
from retrospeedlab.engine.console import Console
from retrospeedlab.games.shared.pad import buttons_of
from retrospeedlab.games.shared.ram import set_word
from retrospeedlab.games.speedrun.windrung import (
    ACTION_TABLE,
    ACTIONS,
    FRAMES_PER_DECISION,
    STAGE_CLASSES,
    MeadowHills,
    WindrungMenu,
    WindrungRam,
    Wrapper,
)
from retrospeedlab.games.windrung import cartridge
from retrospeedlab.games.windrung.balloon import balloon_point, blocked, box, covered
from retrospeedlab.games.windrung.codes import CLEAR, COLLAPSE, FINALE, INTRO, LOST, MAILBOX, PLAY
from retrospeedlab.games.windrung.layout import BALLOON_X, BALLOON_Y, COURSE_CLOCK, DELIVERY, MODE, SKY, VELOCITY_X
from retrospeedlab.games.windrung.skies import LAST_SKY
from retrospeedlab.games.windrung.stage import current_course
from retrospeedlab.games.windrung.tuning import BOLT_PERIOD, SUBPIXELS
from retrospeedlab.games.windrung.winds import GALE
from retrospeedlab.search.environment.levels import level_map
from retrospeedlab.search.environment.wrapper import lost_life
from retrospeedlab.search.ram import viewed
from retrospeedlab.search.route.route_map import RouteMap
from tests.games.windrung.helpers import flying, full_run, playing, press

COLLECTION = GAMES_COLLECTION
NINE_BUTTONS = 9
START_SLOT = 3
SKY_NAMES = ["Meadow Hills", "Chimney Row", "Gull Coast", "Thunderhead", "Spire Peaks", "Storm Eye"]
NOISE_SAMPLES = 600
NOISE_SEED = 23
NOISE_MODES = (INTRO, PLAY, CLEAR, LOST)
CURTAIN_SKY = 3
CURTAIN_APPROACH = 104
CURTAIN_HEIGHT = 136


def info(ram: bytes | bytearray) -> WindrungRam:
    return WindrungRam.from_ram(ram)


def test_the_wrapper_maps_every_sky_to_a_stage() -> None:
    mapped = level_map(Wrapper.levels, Wrapper.state_classes)

    assert list(mapped) == SKY_NAMES
    assert list(mapped.values()) == [(stage.__name__,) for stage in STAGE_CLASSES]
    assert ACTION_TABLE.shape == (len(ACTIONS), FRAMES_PER_DECISION, NINE_BUTTONS)


def test_one_action_presses_start() -> None:
    assert ACTION_TABLE[:, :, START_SLOT].any(axis=1).sum() == 1


def test_the_menu_hands_over_to_the_first_sky() -> None:
    ram = bytearray(cartridge.RAM_SIZE)
    cartridge.reset(ram, False)
    menu = WindrungMenu()
    menu.reset(info(ram))
    assert menu.step(info(ram))[3] is None
    press(ram, "START", 1)

    assert menu.step(info(ram))[3] is MeadowHills


def test_a_stage_ends_on_a_pop_and_hands_over_on_the_next_sky() -> None:
    ram = playing()
    stage = MeadowHills()
    stage.reset(info(ram))
    ram[MODE] = LOST
    assert stage.step(info(ram))[1]

    ram[MODE], ram[SKY] = INTRO, 1
    assert stage.step(info(ram))[3] is STAGE_CLASSES[1]


def test_progress_grows_with_every_letter_and_along_the_run() -> None:
    frames = full_run()
    first = [info(ram).progress() for ram in frames if ram[SKY] == 0 and ram[MODE] in (PLAY, CLEAR)]
    clears = [info(ram).progress() for ram in frames if ram[SKY] == 0 and ram[MODE] == CLEAR]

    assert first[-1] > first[0] and clears[0] < clears[-1]
    assert sum(later >= earlier for earlier, later in zip(first, first[1:])) > len(first) * 3 // 4


def test_progress_rewards_riding_toward_the_mailbox() -> None:
    ram = playing()
    here = info(ram).progress()
    press(ram, "A", 60)
    press(ram, "", 60)

    assert info(ram).progress() > here


def test_progress_marks_a_curtain_that_strikes_before_the_balloon_is_through() -> None:
    ram = flying(CURTAIN_SKY, 0)
    set_word(ram, BALLOON_X, CURTAIN_APPROACH * SUBPIXELS)
    set_word(ram, BALLOON_Y, CURTAIN_HEIGHT * SUBPIXELS)
    ram[VELOCITY_X] = GALE
    guides: set[int] = set()
    for clock in range(0, BOLT_PERIOD, 4):
        set_word(ram, COURSE_CLOCK, clock)
        guides.add(info(ram).guide())

    assert len(guides) == 2


def test_the_ram_reports_position_level_lives_and_story_values() -> None:
    reading = info(playing())

    assert reading.playing() and not reading.failed() and not reading.finished()
    assert reading.position() is not None and reading.level() == 0 and reading.remaining_lives() == 3
    shown = viewed(WindrungRam.shown_fields(), dict(reading.describe()))
    assert shown["Sky"] == 1 and shown["Letter"] == 1 and shown["Balloons"] == 3
    assert len(WindrungRam.shown) <= 6 and len(reading.dynamics()) == 2


def test_only_a_pop_counts_as_a_lost_life() -> None:
    frames = full_run()
    lost = [
        index
        for index, (before, after) in enumerate(zip(frames, frames[1:]))
        if lost_life(info(before).remaining_lives(), info(after))
    ]
    grounded = bytearray(frames[100])
    grounded[MODE] = COLLAPSE

    assert not lost and info(grounded).failed()


def test_any_memory_reads_without_crashing() -> None:
    noise = random.Random(NOISE_SEED)
    for sample in range(NOISE_SAMPLES):
        ram = bytearray(noise.randbytes(cartridge.RAM_SIZE))
        if sample % 3 == 0:
            ram = bytearray(b"\xff" * cartridge.RAM_SIZE)
        ram[MODE] = NOISE_MODES[sample % len(NOISE_MODES)]
        ram[SKY] = sample % (LAST_SKY + 3)
        ram[DELIVERY] = sample % 5
        reading = info(ram)
        reading.progress()
        reading.position()
        reading.describe()
        reading.dynamics()
        reading.remaining_lives()


def test_the_wrapper_reads_the_console_ram(tmp_path: Path) -> None:
    console = Console(COLLECTION, cartridge_name(COLLECTION, "windrung"), False)
    wrapper = Wrapper(console, RouteMap(tmp_path / "route.json"))
    console.step(np.array(buttons_of("START"), dtype=np.int8))

    assert wrapper.read_ram().mode == INTRO


def test_the_full_route_wins_from_power_on_without_a_pop() -> None:
    frames = full_run()

    assert cartridge.won(frames[-1]) and not any(cartridge.won(ram) for ram in frames[:-1])
    assert not any(ram[MODE] in (LOST, COLLAPSE) for ram in frames)


def test_the_full_route_never_clips_and_delivers_only_at_the_mailbox() -> None:
    frames = full_run()
    for before, after in zip(frames, frames[1:]):
        if after[MODE] == PLAY:
            assert not blocked(current_course(after), balloon_point(after))
        if before[MODE] == PLAY and after[MODE] in (CLEAR, FINALE):
            touched = covered(current_course(before), box(balloon_point(after), 0))
            assert any(here == MAILBOX for _, _, here in touched)
        if before[MODE] == PLAY and after[MODE] == FINALE:
            assert after[SKY] == LAST_SKY
