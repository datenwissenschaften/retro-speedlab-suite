import pytest

from retrospeedlab.games.quilt_night import cartridge
from retrospeedlab.games.quilt_night.cloth import interior, on_seam, sewn_at
from retrospeedlab.games.quilt_night.codes import CLEAR, FINALE, INTRO, OVER, PLAY, TITLE, WIN
from retrospeedlab.games.quilt_night.endless_quilts import CAPPED_FROM, endless_quilt
from retrospeedlab.games.quilt_night.fliers import TRAITS
from retrospeedlab.games.quilt_night.layout import (
    CLEARED,
    FLIER_SLOTS,
    LIVES,
    MODE,
    MODE_TIMER,
    PIN_SLOTS,
    PREVIOUS_BUTTONS,
    RUN_SEED,
    SEWN,
    SNIP_SLOTS,
    UNLOCKED,
)
from retrospeedlab.games.quilt_night.needle import needle_point
from retrospeedlab.games.quilt_night.stage import current_quilt, goal_cells
from retrospeedlab.games.quilt_night.tuning import START_POINT, WIN_HOLD_FRAMES
from retrospeedlab.games.shared.pad import buttons_of
from retrospeedlab.games.shared.ram import Memory, word
from tests.games.quilt_night.helpers import FULL_RUN, NOTHING, booted, endless_quilt_at, full_run, press, replay
from tests.games.quilt_night.pilot import QUICK, driver_presses

SEEDS = (0x0000, 0x0001, 0x1D2B, 0x2F00, 0x4242, 0x5A5A, 0x7FFF, 0x8001, 0xA5A5, 0xC0DE, 0xF00D, 0xFFFF)
LEVELS = range(CAPPED_FROM + 14)
FLOWN = ((0x0123, 0), (0x4567, CAPPED_FROM // 2), (0x89AB, CAPPED_FROM + 3))
TITLE_WAIT = 30
WATCHED_FRAMES = 1200
QUILT_LIMIT = 60 * 60 * 3
STILL_LIMIT = 900


def without(ram: Memory, address: int) -> bytes:
    return bytes(ram[:address]) + bytes(ram[address + 1 :])


def endless_run(wait: int) -> bytearray:
    ram = booted(True)
    press(ram, "", wait)
    press(ram, "SELECT", 1)
    return ram


def first_won(frames: tuple[bytes, ...]) -> int:
    return next(index for index, ram in enumerate(frames) if cartridge.won(ram))


def pilot_until(ram: bytearray, modes: tuple[int, ...]) -> None:
    played = 0
    while ram[MODE] not in modes:
        assert played < QUILT_LIMIT
        for held in driver_presses(ram, QUICK):
            cartridge.step(ram, buttons_of(held))
            played += 1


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
    assert len(locked) == len(unlocked) and first_won(locked) == first_won(unlocked)
    for before, after in zip(locked, unlocked):
        assert without(before, UNLOCKED) == without(after, UNLOCKED) and after[UNLOCKED] == 1


def test_the_win_unlocks_endless_only_when_leaving_the_win_screen() -> None:
    frames = full_run()
    ram = bytearray(frames[-1])
    assert all(not frame[UNLOCKED] for frame in frames) and ram[MODE] == FINALE
    while ram[MODE] != WIN:
        cartridge.step(ram, NOTHING)
    press(ram, "", WIN_HOLD_FRAMES)
    assert not ram[UNLOCKED]
    press(ram, "START", 1)
    assert ram[MODE] == TITLE and ram[UNLOCKED]
    press(ram, "", 1)
    press(ram, "SELECT", 1)
    assert ram[MODE] == INTRO and cartridge.endless(bytes(ram))


def test_select_on_the_unlocked_title_starts_an_endless_night() -> None:
    ram = endless_run(TITLE_WAIT)
    state = bytes(ram)
    assert cartridge.endless(state) and not cartridge.won(state) and cartridge.level(state) == 0
    assert current_quilt(ram) == endless_quilt(word(ram, RUN_SEED), 0)
    campaign = booted(True)
    press(campaign, "START", 1)
    assert campaign[MODE] == INTRO and not cartridge.endless(bytes(campaign))


def test_endless_nights_are_deterministic_and_seeded_by_the_title() -> None:
    first, second = endless_run(TITLE_WAIT), endless_run(TITLE_WAIT)
    for _ in range(WATCHED_FRAMES):
        press(first, "A+UP", 1)
        press(second, "A+UP", 1)
        assert first == second
    seeds = word(endless_run(TITLE_WAIT), RUN_SEED), word(endless_run(TITLE_WAIT + 1), RUN_SEED)
    assert seeds[0] != seeds[1]


@pytest.mark.parametrize("seed", SEEDS)
def test_every_generated_quilt_starts_fair(seed: int) -> None:
    for number in LEVELS:
        quilt = endless_quilt(seed, number)
        ram = endless_quilt_at(seed, number)
        assert current_quilt(ram) == quilt and ram[MODE] == PLAY
        assert on_seam(ram, needle_point(ram)) and needle_point(ram) == START_POINT
        assert word(ram, SEWN) < goal_cells(quilt) and quilt.spool > 0
        assert len(quilt.fliers) <= FLIER_SLOTS and len(quilt.snips) <= SNIP_SLOTS and len(quilt.pins) <= PIN_SLOTS
        for flier in quilt.fliers:
            reach = TRAITS[flier.kind].radius
            assert not any(sewn_at(ram, flier.x + dx, flier.y) for dx in (-reach, reach)), (seed, number)
        assert all(on_seam(ram, (snip.column, snip.row)) for snip in quilt.snips)
        assert all(interior(ram, pin) for pin in quilt.pins)


@pytest.mark.parametrize(("seed", "number"), FLOWN)
def test_the_pilot_sews_generated_quilts_through_the_real_step(seed: int, number: int) -> None:
    ram = endless_quilt_at(seed, number)
    pilot_until(ram, (CLEAR, OVER))
    assert ram[MODE] == CLEAR


def test_a_sewn_endless_quilt_leads_to_the_next() -> None:
    seed = 0x0BAD
    ram = endless_quilt_at(seed, 0)
    pilot_until(ram, (CLEAR, OVER))
    assert ram[MODE] == CLEAR and cartridge.level(bytes(ram)) == 0
    lives = ram[LIVES]
    while ram[MODE] == CLEAR:
        cartridge.step(ram, NOTHING)
    assert ram[MODE] == INTRO and cartridge.level(bytes(ram)) == 1 and ram[LIVES] == lives + 1
    assert current_quilt(ram) == endless_quilt(seed, 1) and word(ram, CLEARED) == 1


def test_the_last_thimble_ends_the_night_on_its_own_screen() -> None:
    ram = endless_quilt_at(0x0BAD, 3)
    ram[LIVES] = 1
    press(ram, "A+UP", 24)
    for _ in range(STILL_LIMIT):
        if ram[MODE] == OVER:
            break
        cartridge.step(ram, NOTHING)
    state = bytes(ram)
    assert ram[MODE] == OVER and cartridge.endless(state) and cartridge.level(state) == 3
    assert not cartridge.won(state)
    press(ram, "START", 1)
    assert ram[MODE] == OVER
    press(ram, "", ram[MODE_TIMER])
    press(ram, "START", 1)
    assert ram[MODE] == TITLE and ram[UNLOCKED] and not cartridge.endless(bytes(ram))
