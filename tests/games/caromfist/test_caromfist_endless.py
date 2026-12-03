from retrospeedlab.games.caromfist import cartridge
from retrospeedlab.games.caromfist.codes import FINALE, INTRO, KIND_LETTERS, OVER, PLAY, TITLE, WIN
from retrospeedlab.games.caromfist.endless_locks import (
    ACTIVE_CAP,
    CAPPED_FROM,
    CARGO_CAP,
    CREW_CAP,
    active_cap,
    cargo_count,
    crew_size,
    endless_lock,
)
from retrospeedlab.games.caromfist.layout import (
    CARGO_SLOTS,
    CLEARED,
    FOE_SLOTS,
    HEALTH,
    LIVES,
    MODE,
    MODE_TIMER,
    PREVIOUS_BUTTONS,
    RUN_SEED,
    UNLOCKED,
)
from retrospeedlab.games.caromfist.stage import current_lock
from retrospeedlab.games.caromfist.tuning import BELT_BOTTOM, BELT_TOP, LEFT_WALL, RIGHT_WALL, WIN_HOLD_FRAMES
from retrospeedlab.games.shared.ram import Memory, set_word, word
from tests.games.caromfist.helpers import FULL_RUN, NOTHING, booted, full_run, press, replay, tap, until_play
from tests.games.caromfist.pilot import fight

SEEDS = (0x0000, 0x0001, 0x1D2B, 0x2F00, 0x4242, 0x5A5A, 0x7FFF, 0x8001, 0xA5A5, 0xC0DE, 0xF00D, 0xFFFF)
LEVELS = range(CAPPED_FROM + 14)
FOUGHT_SEEDS = SEEDS[:2]
FOUGHT_LEVELS = (0, CAPPED_FROM // 2, CAPPED_FROM, CAPPED_FROM + 7)
TITLE_WAIT = 30
WATCHED_FRAMES = 1800
LOCK_LIMIT = 9000
LOSS_LIMIT = 30000
DIFFERENT_WAITS = 10
CARGO_MARGIN = 40
SPACING = 40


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
    return until_play(ram)


def first_won(frames: tuple[bytes, ...]) -> int:
    return next(index for index, ram in enumerate(frames) if cartridge.won(ram))


def fair(seed: int, number: int) -> bool:
    lock = endless_lock(seed, number)
    lanes = sorted(offset for _, offset, _ in lock.cargo)
    spaced = all(right - left >= SPACING for left, right in zip(lanes, lanes[1:]))
    inside = all(
        LEFT_WALL + CARGO_MARGIN <= offset <= RIGHT_WALL - CARGO_MARGIN and BELT_TOP < y < BELT_BOTTOM
        for _, offset, y in lock.cargo
    )
    crew = 0 < len(lock.crew) <= CREW_CAP and set(lock.crew) <= set(KIND_LETTERS)
    return crew and 0 < lock.cap <= FOE_SLOTS and len(lock.cargo) <= CARGO_SLOTS and spaced and inside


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
    assert current_lock(ram) == endless_lock(word(ram, RUN_SEED), 0)


def test_start_on_the_unlocked_title_still_starts_the_campaign() -> None:
    ram = booted(True)
    press(ram, "START", 1)

    assert ram[MODE] == INTRO and not cartridge.endless(bytes(ram))


def test_the_same_seed_and_inputs_replay_the_same_run() -> None:
    runs = [until_play(endless_run(TITLE_WAIT)) for _ in range(3)]
    for ram in runs:
        fight(ram, lambda now: word(now, CLEARED) == 1, LOCK_LIMIT)

    assert runs[0] == runs[1] == runs[2] and word(runs[0], CLEARED) == 1


def test_different_waits_give_different_seeds_and_locks() -> None:
    seeds = {word(endless_run(wait), RUN_SEED) for wait in range(TITLE_WAIT, TITLE_WAIT + DIFFERENT_WAITS)}
    locks = {endless_lock(seed, number) for seed in seeds for number in (CAPPED_FROM // 2, CAPPED_FROM)}

    assert len(seeds) == DIFFERENT_WAITS
    assert len(locks) >= DIFFERENT_WAITS


def test_every_generated_lock_is_fair() -> None:
    checked = sum(1 for seed in SEEDS for number in LEVELS if fair(seed, number))

    assert checked == len(SEEDS) * len(LEVELS) >= 300


def test_generated_locks_are_cleared_through_the_real_step() -> None:
    for seed in FOUGHT_SEEDS:
        for number in FOUGHT_LEVELS:
            ram = endless_at(seed, number)
            frames = fight(ram, lambda now: word(now, CLEARED) > number, LOCK_LIMIT)

            assert frames < LOCK_LIMIT and word(ram, CLEARED) == number + 1, (seed, number)
            assert ram[MODE] == PLAY and cartridge.endless(bytes(ram)), (seed, number)


def test_the_ramp_reaches_its_cap() -> None:
    assert crew_size(0) < crew_size(CAPPED_FROM) == CREW_CAP == crew_size(CAPPED_FROM + 40)
    assert active_cap(0) < active_cap(CAPPED_FROM) == ACTIVE_CAP == active_cap(CAPPED_FROM + 40)
    assert cargo_count(0) == 0 < cargo_count(CAPPED_FROM) == CARGO_CAP == cargo_count(CAPPED_FROM + 40)


def test_clearing_a_lock_opens_the_next_generated_one() -> None:
    ram = until_play(endless_run(TITLE_WAIT))
    seed = word(ram, RUN_SEED)
    fight(ram, lambda now: word(now, CLEARED) == 1, LOCK_LIMIT)

    assert cartridge.endless(bytes(ram)) and cartridge.level(bytes(ram)) == 1
    assert current_lock(ram) == endless_lock(seed, 1) and not cartridge.won(bytes(ram))


def test_losing_the_last_life_ends_the_run_and_start_returns_to_the_title() -> None:
    ram = until_play(endless_run(TITLE_WAIT))
    ram[LIVES] = 1
    for _ in range(LOSS_LIMIT):
        if ram[MODE] == OVER:
            break
        ram[HEALTH] = min(ram[HEALTH], 1)
        press(ram, "RIGHT", 1)

    over = bytes(ram)
    assert ram[MODE] == OVER and cartridge.endless(over) and not cartridge.won(over)
    assert cartridge.level(over) == word(ram, CLEARED)
    tap(ram, "START")
    assert ram[MODE] == OVER
    press(ram, "", ram[MODE_TIMER])
    tap(ram, "START")
    assert ram[MODE] == TITLE and ram[UNLOCKED] == 1 and not cartridge.endless(bytes(ram))
