import pytest

from retrospeedlab.games.duskstep import cartridge, stage
from retrospeedlab.games.duskstep.campaign import CAMPAIGN
from retrospeedlab.games.duskstep.codes import FINALE, INTRO, OVER, PLAY, TITLE, WIN
from retrospeedlab.games.duskstep.endless_segments import CAPPED_FROM, FIRST, pool
from retrospeedlab.games.duskstep.fox import fox_px
from retrospeedlab.games.duskstep.layout import (
    CHECKPOINT_SEGMENT,
    CLEARED,
    FOX_Y,
    GROUNDED,
    LIVES,
    MODE,
    MODE_TIMER,
    PREVIOUS_BUTTONS,
    RUN_SEED,
    UNLOCKED,
)
from retrospeedlab.games.duskstep.segments import LIBRARY
from retrospeedlab.games.duskstep.stage import generated, segment_at
from retrospeedlab.games.duskstep.street import Route, Segment, pattern
from retrospeedlab.games.duskstep.transitions import spawn_at, switch
from retrospeedlab.games.duskstep.tuning import (
    BAND_HEIGHT,
    CHECKPOINT_EVERY,
    LOST_FRAMES,
    SEGMENT_WIDTH,
    SUBPIXELS,
    WIN_HOLD_FRAMES,
)
from retrospeedlab.games.shared.ram import Memory, set_triple, set_word, word
from tests.games.duskstep.helpers import FULL_RUN, NOTHING, booted, full_run, playing, press, replay, tap
from tests.games.duskstep.pilot import run_until

SEEDS = (0x0000, 0x0001, 0x1D2B, 0x2F00, 0x4242, 0x5A5A, 0x7FFF, 0x8001, 0xA5A5, 0xC0DE, 0xF00D, 0xFFFF)
LEVELS = range(CAPPED_FROM + 14)
FLOWN_SEEDS = SEEDS[:2]
FLOWN_LEVELS = (0, CAPPED_FROM // 2, CAPPED_FROM, CAPPED_FROM + 7)
LEVEL_STEPS = 400
SEGMENT_STEPS = 120
BEAM = 24
TITLE_WAIT = 30
WATCHED_FRAMES = 1800
DIFFERENT_WAITS = 10
WIDEST_GAP = 3
WALL = "4"
OPEN = frozenset(".-#")


def without(ram: Memory, address: int) -> bytes:
    return bytes(ram[:address] + ram[address + 1 :])


def endless_run(wait: int) -> bytearray:
    ram = booted(True)
    press(ram, "", wait)
    press(ram, "SELECT", 1)
    return ram


def endless_at(seed: int, level: int) -> bytearray:
    ram = endless_run(TITLE_WAIT)
    set_word(ram, RUN_SEED, seed)
    set_word(ram, CLEARED, level)
    set_triple(ram, CHECKPOINT_SEGMENT, level * CHECKPOINT_EVERY)
    spawn_at(ram, level * CHECKPOINT_EVERY)
    switch(ram, PLAY, 0)
    return ram


def tumble(ram: bytearray) -> None:
    ram[GROUNDED] = 0
    set_word(ram, FOX_Y, BAND_HEIGHT * SUBPIXELS)
    press(ram, "", LOST_FRAMES + 1)


def first_won(frames: tuple[bytes, ...]) -> int:
    return next(index for index, ram in enumerate(frames) if cartridge.won(ram))


def fair(segment: Segment) -> bool:
    noon, midnight = (pattern(layer) for layer in segment.layers)
    gap = widest = 0
    for top, bottom in zip(noon, midnight, strict=True):
        if top == bottom == WALL:
            return False
        gap = gap + 1 if top in OPEN and bottom in OPEN else 0
        widest = max(widest, gap)
    return widest <= WIDEST_GAP


def test_select_on_the_locked_title_changes_nothing() -> None:
    pressed, idle = booted(False), booted(False)
    press(pressed, "", TITLE_WAIT)
    press(idle, "", TITLE_WAIT)
    press(pressed, "SELECT", 1)
    press(idle, "", 1)

    assert without(pressed, PREVIOUS_BUTTONS) == without(idle, PREVIOUS_BUTTONS)
    for _ in range(WATCHED_FRAMES):
        press(pressed, "", 1)
        press(idle, "", 1)
        assert pressed == idle
    assert pressed[MODE] == TITLE and not cartridge.endless(bytes(pressed))


def test_the_full_route_wins_on_the_same_frame_when_unlocked() -> None:
    locked, unlocked = full_run(), tuple(replay(FULL_RUN, True))

    assert len(locked) == len(unlocked)
    assert first_won(locked) == first_won(unlocked)
    for before, after in zip(locked, unlocked):
        assert without(before, UNLOCKED) == without(after, UNLOCKED)
        assert after[UNLOCKED] == 1


def test_the_win_unlocks_endless_only_when_leaving_the_win_screen() -> None:
    frames = full_run()
    ram = bytearray(frames[-1])

    assert all(not frame[UNLOCKED] for frame in frames)
    assert ram[MODE] == FINALE
    while ram[MODE] != WIN:
        cartridge.step(ram, NOTHING)
    press(ram, "", WIN_HOLD_FRAMES)
    assert not ram[UNLOCKED]
    tap(ram, "START")
    assert ram[MODE] == TITLE and ram[UNLOCKED] == 1


def test_select_on_the_unlocked_title_starts_endless() -> None:
    ram = endless_run(TITLE_WAIT)

    assert cartridge.endless(bytes(ram)) and not cartridge.won(bytes(ram))
    assert cartridge.level(bytes(ram)) == 0 and ram[MODE] == INTRO
    assert segment_at(ram, 0) == FIRST and segment_at(ram, 1) == generated(word(ram, RUN_SEED), 1)


def test_start_on_the_unlocked_title_still_starts_the_campaign() -> None:
    ram = booted(True)
    press(ram, "START", 1)

    assert ram[MODE] == INTRO and not cartridge.endless(bytes(ram))


def test_the_same_seed_and_inputs_replay_the_same_run() -> None:
    ram = endless_run(TITLE_WAIT)
    press(ram, "", ram[MODE_TIMER])
    presses = run_until(ram, lambda state: word(state, CLEARED) > 0, LEVEL_STEPS, BEAM)
    assert presses is not None
    copies = [endless_run(TITLE_WAIT) for _ in range(2)]
    for copy in copies:
        press(copy, "", copy[MODE_TIMER])
        for names in presses:
            press(copy, names, 1)

    assert copies[0] == copies[1] == ram


def test_different_waits_give_different_seeds_and_streets() -> None:
    seeds = {word(endless_run(wait), RUN_SEED) for wait in range(TITLE_WAIT, TITLE_WAIT + DIFFERENT_WAITS)}
    streets = {
        tuple(generated(seed, number).name for number in range(1, CHECKPOINT_EVERY * CAPPED_FROM, 3)) for seed in seeds
    }

    assert len(seeds) == DIFFERENT_WAITS
    assert len(streets) == DIFFERENT_WAITS


def test_every_generated_segment_is_fair() -> None:
    checked = 0
    for seed in SEEDS:
        for level in LEVELS:
            for offset in range(CHECKPOINT_EVERY):
                assert fair(generated(seed, level * CHECKPOINT_EVERY + offset)), (seed, level, offset)
                checked += 1

    assert checked >= 1000


def test_every_segment_of_the_library_is_crossed_from_the_base_pace(monkeypatch: pytest.MonkeyPatch) -> None:
    for segment in LIBRARY:
        monkeypatch.setattr(stage, "CAMPAIGN", (Route("TRIAL", (FIRST, segment, FIRST), ()),) * len(CAMPAIGN))
        ram = playing()
        spawn_at(ram, 1)
        found = run_until(ram, lambda state: fox_px(state) >= 2 * SEGMENT_WIDTH, SEGMENT_STEPS, BEAM)
        assert found is not None, segment.name


def test_generated_levels_are_crossed_through_the_real_step() -> None:
    for seed in FLOWN_SEEDS:
        for level in FLOWN_LEVELS:
            ram = endless_at(seed, level)
            presses = run_until(ram, lambda state, done=level: word(state, CLEARED) > done, LEVEL_STEPS, BEAM)

            assert presses is not None, (seed, level)
            assert word(ram, CLEARED) == level + 1 and ram[MODE] == PLAY, (seed, level)


def test_the_ramp_reaches_its_cap() -> None:
    easy, hard, beyond = pool(0), pool(CAPPED_FROM), pool(CAPPED_FROM + 40)

    assert max(each.tier for each in easy) < min(each.tier for each in hard)
    assert hard == beyond and set(easy) != set(hard)


def test_a_checkpoint_counts_one_more_level() -> None:
    ram = endless_run(TITLE_WAIT)
    press(ram, "", ram[MODE_TIMER])
    assert run_until(ram, lambda state: word(state, CLEARED) > 0, LEVEL_STEPS, BEAM) is not None

    assert ram[MODE] == PLAY and cartridge.endless(bytes(ram)) and cartridge.level(bytes(ram)) == 1
    assert fox_px(ram) // SEGMENT_WIDTH == CHECKPOINT_EVERY and not cartridge.won(bytes(ram))


def test_the_last_life_ends_the_run_and_start_returns_to_the_title() -> None:
    ram = endless_run(TITLE_WAIT)
    press(ram, "", ram[MODE_TIMER])
    ram[LIVES] = 1
    tumble(ram)

    over = bytes(ram)
    assert ram[MODE] == OVER and cartridge.endless(over) and not cartridge.won(over)
    assert cartridge.level(over) == word(ram, CLEARED)
    tap(ram, "START")
    assert ram[MODE] == OVER
    press(ram, "", ram[MODE_TIMER])
    tap(ram, "START")
    assert ram[MODE] == TITLE and ram[UNLOCKED] == 1 and not cartridge.endless(bytes(ram))
