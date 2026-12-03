from collections.abc import Iterator
from dataclasses import replace
from itertools import cycle, islice

import numpy as np
import pytest

from retrospeedlab.engine.screen import HEADLESS
from retrospeedlab.games.deepset import cartridge
from retrospeedlab.games.deepset.body import place_hero
from retrospeedlab.games.deepset.codes import ALIVE, CLEAR, ENDED, INTRO, PLAY, STONE, TITLE, WIN
from retrospeedlab.games.deepset.depths import DEPTHS, current_depth
from retrospeedlab.games.deepset.endless_levels import RAMP_CAP, endless_level
from retrospeedlab.games.deepset.harm import die
from retrospeedlab.games.deepset.layout import (
    DEPTH,
    ENDLESS_LIVES,
    ENDLESS_SEED,
    FOE_SIZE,
    FOE_STATE,
    FOES,
    GROUNDED,
    HERO_VY,
    MODE,
    PREVIOUS_BUTTONS,
    UNLOCKED,
)
from retrospeedlab.games.deepset.plans import BOSS_DEPTH
from retrospeedlab.games.deepset.tuning import COLUMNS, DYING_FRAMES, HERO_HEIGHT, SCREEN_WIDTH, TILE, WIN_LOCK_FRAMES
from retrospeedlab.games.shared.pad import buttons_of
from retrospeedlab.games.shared.ram import set_word, word
from tests.games.deepset.helpers import FULL_RUN, final_ram, powered_on, press, replay, wait_for
from tests.games.deepset.reach import solvable

TITLE_FRAMES = 40
SEEDS = (0x0000, 0x0001, 0x1234, 0xBEEF, 0xDEE5, 0xFFFF)
LEVELS = range(RAMP_CAP * 3)
PLAY_SCRIPT = (("B+LEFT", 24), ("A", 3), ("", 6), ("B+RIGHT", 30), ("A+RIGHT", 4), ("B", 20))
SCRIPT_FRAMES = 900
BUSY_SCREEN_COLORS = 6
EXIT_X = SCREEN_WIDTH // 2 - TILE + 1


def endless_run(wait: int) -> bytearray:
    ram = powered_on(True)
    press(ram, "", wait)
    press(ram, "SELECT", 1)
    return ram


def playing_endless(wait: int) -> bytearray:
    ram = endless_run(wait)
    wait_for(ram, PLAY)
    return ram


def scripted() -> Iterator[tuple[bool, ...]]:
    steps = cycle(PLAY_SCRIPT)
    return islice((buttons_of(names) for names, frames in steps for _ in range(frames)), SCRIPT_FRAMES)


def played(wait: int) -> list[bytes]:
    ram = endless_run(wait)
    frames: list[bytes] = []
    for buttons in scripted():
        cartridge.step(ram, buttons)
        frames.append(bytes(ram))
    return frames


def changed(first: bytes, second: bytes) -> set[int]:
    return {index for index, (a, b) in enumerate(zip(first, second, strict=True)) if a != b}


def test_select_on_a_locked_title_changes_nothing() -> None:
    pressed, idle = powered_on(False), powered_on(False)
    for frame in range(TITLE_FRAMES):
        press(pressed, "SELECT" if frame % 3 == 0 else "", 1)
        press(idle, "", 1)
        assert changed(bytes(pressed), bytes(idle)) <= {PREVIOUS_BUTTONS}
    press(pressed, "", 1)
    press(idle, "", 1)
    assert pressed == idle and pressed[MODE] == TITLE


def test_unlocked_full_route_wins_on_the_same_frame_with_only_the_unlock_byte_changed() -> None:
    won_at: list[int] = []
    for frame, (locked, unlocked) in enumerate(zip(replay(FULL_RUN, False), replay(FULL_RUN, True), strict=True)):
        assert changed(locked, unlocked) == {UNLOCKED}, frame
        if cartridge.won(locked) and not won_at:
            won_at.append(frame)
        assert cartridge.won(locked) == cartridge.won(unlocked), frame
    assert won_at


def test_leaving_the_win_screen_unlocks_endless_mode() -> None:
    ram = bytearray(final_ram(FULL_RUN))
    assert ram[MODE] == WIN and not ram[UNLOCKED]
    press(ram, "", WIN_LOCK_FRAMES)
    press(ram, "START", 1)
    assert ram[MODE] == TITLE and ram[UNLOCKED]
    press(ram, "", 1)
    press(ram, "SELECT", 1)
    assert cartridge.endless(bytes(ram))


def test_select_on_an_unlocked_title_starts_endless() -> None:
    ram = endless_run(TITLE_FRAMES)
    assert ram[MODE] == INTRO
    assert cartridge.endless(bytes(ram)) and not cartridge.won(bytes(ram)) and cartridge.level(bytes(ram)) == 0
    wait_for(ram, PLAY)
    assert current_depth(ram) is endless_level(word(ram, ENDLESS_SEED), 0).depth


def test_start_on_an_unlocked_title_still_starts_the_campaign() -> None:
    ram = powered_on(True)
    press(ram, "START+SELECT", 1)
    assert ram[MODE] == INTRO and not cartridge.endless(bytes(ram)) and ram[DEPTH] == 0


def test_the_same_seed_and_inputs_replay_the_same_run() -> None:
    assert played(TITLE_FRAMES) == played(TITLE_FRAMES)


def test_different_seeds_dig_different_levels() -> None:
    first, second = endless_run(TITLE_FRAMES), endless_run(TITLE_FRAMES + 1)
    seeds = word(first, ENDLESS_SEED), word(second, ENDLESS_SEED)
    assert seeds[0] != seeds[1]
    for number in LEVELS:
        assert endless_level(seeds[0], number).depth.tiles != endless_level(seeds[1], number).depth.tiles
    assert played(TITLE_FRAMES)[-1] != played(TITLE_FRAMES + 1)[-1]


def test_levels_grow_longer_up_to_the_cap() -> None:
    rows = [sum(endless_level(seed, number).depth.rows for seed in SEEDS) for number in (0, RAMP_CAP)]
    assert rows[0] < rows[1]
    assert all(endless_level(seed, 0).theme == 0 for seed in SEEDS)
    assert all(endless_level(seed, number).theme < BOSS_DEPTH for seed in SEEDS for number in LEVELS)


def test_every_generated_level_can_be_descended_from_the_spawn_and_every_lantern() -> None:
    assert all(solvable(depth) for depth in DEPTHS[:BOSS_DEPTH])
    for seed in SEEDS:
        for number in LEVELS:
            assert solvable(endless_level(seed, number).depth), (seed, number)


def test_the_descent_check_rejects_a_sealed_shaft() -> None:
    depth = endless_level(SEEDS[0], 0).depth
    sealed = bytearray(depth.tiles)
    middle = depth.rows // 2 * COLUMNS
    sealed[middle : middle + COLUMNS] = bytes([STONE]) * COLUMNS
    assert not solvable(replace(depth, tiles=bytes(sealed)))


def test_falling_out_of_a_level_clears_it_and_digs_the_next() -> None:
    ram = playing_endless(TITLE_FRAMES)
    seed = word(ram, ENDLESS_SEED)
    place_hero(ram, EXIT_X, current_depth(ram).height - HERO_HEIGHT - 1)
    set_word(ram, HERO_VY, 0)
    ram[GROUNDED] = 0
    wait_for(ram, CLEAR)
    assert cartridge.level(bytes(ram)) == 0
    wait_for(ram, INTRO)
    assert cartridge.level(bytes(ram)) == 1
    wait_for(ram, PLAY)
    following = endless_level(seed, 1)
    assert current_depth(ram) is following.depth and ram[DEPTH] == following.theme
    assert all(ram[FOES + slot * FOE_SIZE + FOE_STATE] == ALIVE for slot in range(len(following.depth.foes)))


def test_a_death_costs_a_life_and_the_last_one_ends_the_run() -> None:
    ram = playing_endless(TITLE_FRAMES)
    lives = ram[ENDLESS_LIVES]
    die(ram)
    press(ram, "", DYING_FRAMES + 1)
    assert ram[MODE] == PLAY and ram[ENDLESS_LIVES] == lives - 1
    ram[ENDLESS_LIVES] = 1
    die(ram)
    press(ram, "", DYING_FRAMES + 1)
    assert ram[MODE] == ENDED and cartridge.endless(bytes(ram)) and not cartridge.won(bytes(ram))
    press(ram, "START", 1)
    assert ram[MODE] == ENDED
    press(ram, "", WIN_LOCK_FRAMES)
    press(ram, "START", 1)
    assert ram[MODE] == TITLE and not cartridge.endless(bytes(ram)) and ram[UNLOCKED]


@pytest.fixture(scope="module")
def console() -> Iterator[None]:
    HEADLESS.stage(cartridge.__name__, cartridge)
    yield


def busy(ram: bytes) -> bool:
    cartridge.draw(ram)
    return len(np.unique(HEADLESS.screen().reshape(-1, 3), axis=0)) >= BUSY_SCREEN_COLORS


def test_endless_screens_draw(console: None) -> None:
    ram = endless_run(TITLE_FRAMES)
    assert busy(bytes(powered_on(True))) and busy(bytes(ram))
    wait_for(ram, PLAY)
    assert busy(bytes(ram))
    ram[ENDLESS_LIVES] = 1
    die(ram)
    press(ram, "", DYING_FRAMES + 1)
    assert busy(bytes(ram))
