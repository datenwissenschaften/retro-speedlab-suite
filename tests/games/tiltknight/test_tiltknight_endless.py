from retrospeedlab.games.shared.ram import Memory, set_word, word
from retrospeedlab.games.tiltknight import cartridge
from retrospeedlab.games.tiltknight.codes import FINALE, INTRO, OVER, PLAY, PLUNGE, TITLE, WIN
from retrospeedlab.games.tiltknight.endless_tables import (
    CAPPED_FROM,
    MOST_TARGETS,
    endless_table,
    endless_tier,
    target_count,
)
from retrospeedlab.games.tiltknight.layout import (
    BALLS,
    CLEARED,
    MODE,
    MODE_TIMER,
    PREVIOUS_BUTTONS,
    RUN_SEED,
    TIER,
    UNLOCKED,
)
from retrospeedlab.games.tiltknight.stage import current_table
from retrospeedlab.games.tiltknight.transitions import begin_floor
from retrospeedlab.games.tiltknight.tuning import TOP_TIER, WIN_HOLD_FRAMES
from tests.games.tiltknight.clearance import open_around_every_shield, open_lift
from tests.games.tiltknight.helpers import FULL_RUN, NOTHING, booted, full_run, press, replay, tap
from tests.games.tiltknight.pilot import fly

SEEDS = (0x0000, 0x0001, 0x1D2B, 0x2F00, 0x4242, 0x5A5A, 0x7FFF, 0x8001, 0xA5A5, 0xC0DE, 0xF00D, 0xFFFF)
LEVELS = range(CAPPED_FROM + 20)
FLOWN_SEEDS = SEEDS[:2]
FLOWN_LEVELS = (0, CAPPED_FROM // 2, CAPPED_FROM + 3)
TITLE_WAIT = 30
WATCHED_FRAMES = 1800
LEVEL_LIMIT = 30000
LOSS_LIMIT = 20000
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
    begin_floor(ram)
    ram[MODE], ram[MODE_TIMER] = PLAY, 0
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
    assert cartridge.level(bytes(ram)) == 0 and ram[MODE] == PLUNGE
    assert current_table(ram) == endless_table(word(ram, RUN_SEED), 0)


def test_start_on_the_unlocked_title_still_starts_the_campaign() -> None:
    ram = booted(True)
    press(ram, "START", 1)

    assert ram[MODE] == PLUNGE and not cartridge.endless(bytes(ram))


def test_the_same_seed_and_inputs_replay_the_same_run() -> None:
    ram = endless_run(TITLE_WAIT)
    presses = fly(ram, lambda now: word(now, CLEARED) == 1, LEVEL_LIMIT)
    copies = [endless_run(TITLE_WAIT) for _ in range(2)]
    for copy in copies:
        for names in presses:
            press(copy, names, 1)

    assert copies[0] == copies[1] == ram


def test_different_waits_give_different_seeds_and_floors() -> None:
    seeds = {word(endless_run(wait), RUN_SEED) for wait in range(TITLE_WAIT, TITLE_WAIT + DIFFERENT_WAITS)}
    tables = {endless_table(seed, number) for seed in seeds for number in (CAPPED_FROM // 2, CAPPED_FROM)}

    assert len(seeds) == DIFFERENT_WAITS
    assert len(tables) >= DIFFERENT_WAITS


def test_every_generated_floor_leaves_room_around_each_shield() -> None:
    checked = 0
    for seed in SEEDS:
        for number in LEVELS:
            table = endless_table(seed, number)
            assert table.ramp is not None and table.targets() == target_count(number), (seed, number)
            assert open_around_every_shield(table) and open_lift(table), (seed, number)
            checked += 1

    assert checked >= 300


def test_generated_floors_are_climbed_through_the_real_step() -> None:
    for seed in FLOWN_SEEDS:
        for number in FLOWN_LEVELS:
            ram = endless_at(seed, number)
            fly(ram, lambda now: word(now, CLEARED) > number or now[MODE] == OVER, LEVEL_LIMIT)

            assert word(ram, CLEARED) == number + 1 and ram[MODE] == INTRO, (seed, number)


def test_the_ramp_reaches_its_cap() -> None:
    easy, hard = endless_at(SEEDS[0], 0), endless_at(SEEDS[0], CAPPED_FROM)

    assert target_count(0) < target_count(CAPPED_FROM) == MOST_TARGETS == target_count(CAPPED_FROM + 40)
    assert easy[TIER] == 0 and hard[TIER] == TOP_TIER == endless_tier(CAPPED_FROM + 40)


def test_climbing_a_floor_starts_the_next_generated_one() -> None:
    ram = endless_run(TITLE_WAIT)
    seed = word(ram, RUN_SEED)
    fly(ram, lambda now: word(now, CLEARED) == 1, LEVEL_LIMIT)

    assert ram[MODE] == INTRO and cartridge.endless(bytes(ram)) and cartridge.level(bytes(ram)) == 1
    assert current_table(ram) == endless_table(seed, 1) and not cartridge.won(bytes(ram))


def test_losing_the_last_ball_ends_the_run_and_start_returns_to_the_title() -> None:
    ram = endless_run(TITLE_WAIT)
    ram[BALLS] = 1
    for _ in range(LOSS_LIMIT):
        if ram[MODE] == OVER:
            break
        press(ram, "DOWN" if ram[MODE] == PLUNGE else "", 40)
        press(ram, "", 1)

    over = bytes(ram)
    assert ram[MODE] == OVER and cartridge.endless(over) and not cartridge.won(over)
    assert cartridge.level(over) == word(ram, CLEARED)
    tap(ram, "START")
    assert ram[MODE] == OVER
    press(ram, "", ram[MODE_TIMER])
    tap(ram, "START")
    assert ram[MODE] == TITLE and ram[UNLOCKED] == 1 and not cartridge.endless(bytes(ram))
