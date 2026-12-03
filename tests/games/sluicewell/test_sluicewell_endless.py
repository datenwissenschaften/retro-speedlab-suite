from retrospeedlab.games.shared.ram import Memory, set_word, word
from retrospeedlab.games.sluicewell import cartridge
from retrospeedlab.games.sluicewell.codes import FINALE, INTRO, JAM, OVER, TITLE, WIN
from retrospeedlab.games.sluicewell.endless_levels import (
    CAPPED_FROM,
    DEBRIS_CAP,
    GRAVITY_CAP,
    NAME_LIMIT,
    QUOTA_CAP,
    RISE_CAP,
    SURGE_CAP,
    endless_lock,
)
from retrospeedlab.games.sluicewell.flow import begin_intro
from retrospeedlab.games.sluicewell.layout import CLEARED, MODE, MODE_TIMER, PREVIOUS_BUTTONS, RUN_SEED, UNLOCKED
from retrospeedlab.games.sluicewell.stage import current_lock
from retrospeedlab.games.sluicewell.tuning import COLUMNS, ROWS, WIN_HOLD_FRAMES
from retrospeedlab.games.sluicewell.well import RUBBLE_MARK
from tests.games.sluicewell.helpers import FULL_RUN, NOTHING, booted, full_run, press, replay, tap
from tests.games.sluicewell.pilot import fly

SEEDS = (0x0000, 0x0001, 0x1D2B, 0x2F00, 0x4242, 0x5A5A, 0x7FFF, 0x8001, 0xA5A5, 0xC0DE, 0xF00D, 0xFFFF)
LEVELS = range(CAPPED_FROM + 14)
FLOWN_SEEDS = SEEDS[:3]
FLOWN_LEVELS = (0, CAPPED_FROM // 2, CAPPED_FROM, CAPPED_FROM + 7)
TITLE_WAIT = 30
WATCHED_FRAMES = 1800
LEVEL_LIMIT = 20000
SPAWN_ROOM = 4
DIFFERENT_WAITS = 10


def without(ram: Memory, address: int) -> bytes:
    return bytes(ram[:address] + ram[address + 1 :])


def endless_run(wait: int) -> bytearray:
    ram = booted(True)
    press(ram, "", wait)
    press(ram, "SELECT", 1)
    return ram


def endless_at(seed: int, number: int) -> bytearray:
    ram = endless_run(TITLE_WAIT)
    set_word(ram, RUN_SEED, seed)
    set_word(ram, CLEARED, number)
    begin_intro(ram)
    return ram


def first_won(frames: tuple[bytes, ...]) -> int:
    return next(index for index, ram in enumerate(frames) if cartridge.won(ram))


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


def test_start_on_the_unlocked_title_still_starts_the_campaign() -> None:
    ram = booted(True)
    press(ram, "START", 1)

    assert ram[MODE] == INTRO and not cartridge.endless(bytes(ram))


def test_the_same_seed_and_inputs_replay_the_same_run() -> None:
    ram = endless_run(TITLE_WAIT)
    presses = fly(ram, lambda now: word(now, CLEARED) == 1, LEVEL_LIMIT)
    copies = [endless_run(TITLE_WAIT) for _ in range(2)]
    for copy in copies:
        for names in presses:
            press(copy, names, 1)

    assert copies[0] == copies[1] == ram


def test_different_waits_give_different_seeds_and_locks() -> None:
    seeds = {word(endless_run(wait), RUN_SEED) for wait in range(TITLE_WAIT, TITLE_WAIT + DIFFERENT_WAITS)}
    layouts = {endless_lock(seed, number).debris for seed in seeds for number in (CAPPED_FROM // 2, CAPPED_FROM)}

    assert len(seeds) == DIFFERENT_WAITS
    assert len(layouts) >= DIFFERENT_WAITS


def fair_debris(debris: tuple[str, ...]) -> bool:
    for depth, pattern in enumerate(debris):
        if len(pattern) != COLUMNS or RUBBLE_MARK * COLUMNS == pattern:
            return False
        for x, mark in enumerate(pattern):
            if mark != RUBBLE_MARK and any(row[x] == RUBBLE_MARK for row in debris[:depth]):
                return False
    return True


def test_every_generated_lock_is_fair() -> None:
    checked = 0
    for seed in SEEDS:
        for number in LEVELS:
            lock = endless_lock(seed, number)
            assert lock.quota <= QUOTA_CAP and lock.gravity >= GRAVITY_CAP and lock.rise <= RISE_CAP
            assert lock.surge == 0 or lock.surge >= SURGE_CAP
            assert len(lock.debris) <= min(DEBRIS_CAP, ROWS - SPAWN_ROOM) and len(lock.name) <= NAME_LIMIT
            assert fair_debris(lock.debris), (seed, number)
            checked += 1

    assert checked >= 300


def test_generated_locks_are_cleared_through_the_real_step() -> None:
    for seed in FLOWN_SEEDS:
        for number in FLOWN_LEVELS:
            ram = endless_at(seed, number)
            fly(ram, lambda now: word(now, CLEARED) > number or now[MODE] in (JAM, OVER), LEVEL_LIMIT)

            assert word(ram, CLEARED) == number + 1 and ram[MODE] == INTRO, (seed, number)


def test_the_ramp_reaches_its_cap() -> None:
    easy, hard = endless_lock(SEEDS[0], 0), endless_lock(SEEDS[0], CAPPED_FROM)

    assert (len(easy.debris), easy.surge) == (0, 0) and easy.quota < hard.quota
    assert (hard.quota, hard.gravity, hard.rise, len(hard.debris), hard.surge) == (
        QUOTA_CAP,
        GRAVITY_CAP,
        RISE_CAP,
        DEBRIS_CAP,
        SURGE_CAP,
    )
    assert endless_lock(SEEDS[0], CAPPED_FROM + 40).quota == QUOTA_CAP


def test_clearing_a_lock_starts_the_next_generated_one() -> None:
    ram = endless_run(TITLE_WAIT)
    seed = word(ram, RUN_SEED)
    fly(ram, lambda now: word(now, CLEARED) == 1, LEVEL_LIMIT)

    assert ram[MODE] == INTRO and cartridge.endless(bytes(ram)) and cartridge.level(bytes(ram)) == 1
    assert current_lock(ram) == endless_lock(seed, 1) and not cartridge.won(bytes(ram))


def test_a_jam_ends_the_run_and_start_returns_to_the_title() -> None:
    ram = endless_run(TITLE_WAIT)
    for _ in range(LEVEL_LIMIT):
        if ram[MODE] == OVER:
            break
        tap(ram, "UP")

    over = bytes(ram)
    assert ram[MODE] == OVER and cartridge.endless(over) and not cartridge.won(over)
    assert cartridge.level(over) == word(ram, CLEARED)
    tap(ram, "START")
    assert ram[MODE] == OVER
    press(ram, "", ram[MODE_TIMER])
    tap(ram, "START")
    assert ram[MODE] == TITLE and ram[UNLOCKED] == 1 and not cartridge.endless(bytes(ram))
