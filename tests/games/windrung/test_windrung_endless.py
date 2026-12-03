from retrospeedlab.games.shared.ram import Memory, set_word, word
from retrospeedlab.games.windrung import cartridge
from retrospeedlab.games.windrung.codes import CLEAR, INTRO, OVER, THORN, TITLE, WIN
from retrospeedlab.games.windrung.drift import reachable
from retrospeedlab.games.windrung.endless_courses import CAPPED_FROM, endless_course, ramp
from retrospeedlab.games.windrung.layout import (
    BALLOON_X,
    BALLOON_Y,
    CLEARED,
    LIVES,
    MODE,
    MODE_TIMER,
    PREVIOUS_BUTTONS,
    RUN_SEED,
    UNLOCKED,
)
from retrospeedlab.games.windrung.stage import current_course
from retrospeedlab.games.windrung.transitions import begin_course
from retrospeedlab.games.windrung.tuning import SUBPIXELS, TILE, WIN_HOLD_FRAMES
from tests.games.windrung.helpers import FULL_RUN, NOTHING, booted, full_run, press, replay, tap, until_play
from tests.games.windrung.pilot import fly_course
from tests.games.windrung.test_windrung_courses import traps

SEEDS = (0x0000, 0x0001, 0x1D2B, 0x2F00, 0x4242, 0x5A5A, 0x7FFF, 0x8001, 0xA5A5, 0xC0DE, 0xF00D, 0xFFFF)
LEVELS = range(CAPPED_FROM + 10)
FLOWN_SEEDS = (0x0001, 0x1D2B)
FLOWN_LEVELS = (0, CAPPED_FROM // 2, CAPPED_FROM + 7)
TITLE_WAIT = 30
WATCHED_FRAMES = 1800
DIFFERENT_WAITS = 10
FAR_LEVEL = CAPPED_FROM + 40
LOSS_LIMIT = 400
SEA_LEVEL = 7


def without(ram: Memory, address: int) -> bytes:
    return bytes(ram[:address] + ram[address + 1 :])


def delivered(ram: Memory) -> bool:
    return ram[MODE] == CLEAR


def endless_run(wait: int) -> bytearray:
    ram = booted(True)
    press(ram, "", wait)
    press(ram, "SELECT", 1)
    return ram


def endless_at(seed: int, number: int) -> bytearray:
    ram = endless_run(TITLE_WAIT)
    set_word(ram, RUN_SEED, seed)
    set_word(ram, CLEARED, number)
    begin_course(ram)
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
    assert current_course(ram) is endless_course(word(ram, RUN_SEED), 0)


def test_start_on_the_unlocked_title_still_starts_the_campaign() -> None:
    ram = booted(True)
    press(ram, "START", 1)

    assert ram[MODE] == INTRO and not cartridge.endless(bytes(ram))


def test_the_same_seed_and_inputs_replay_the_same_run() -> None:
    ram = until_play(endless_run(TITLE_WAIT))
    start = bytes(ram)
    presses = fly_course(ram, delivered)
    assert presses is not None
    copies = [bytearray(start) for _ in range(2)]
    for copy in copies:
        for names in presses:
            press(copy, names, 1)

    assert copies[0] == copies[1] == ram


def test_different_waits_give_different_seeds_and_courses() -> None:
    seeds = {word(endless_run(wait), RUN_SEED) for wait in range(TITLE_WAIT, TITLE_WAIT + DIFFERENT_WAITS)}
    courses = {endless_course(seed, number).rows for seed in seeds for number in (CAPPED_FROM // 2, CAPPED_FROM)}

    assert len(seeds) == DIFFERENT_WAITS
    assert len(courses) >= DIFFERENT_WAITS


def test_every_generated_course_reaches_its_mailbox_without_a_trap() -> None:
    checked = 0
    for seed in SEEDS:
        for number in LEVELS:
            course = endless_course(seed, number)
            assert reachable(course) and not traps(course), (seed, number)
            checked += 1

    assert checked >= 300


def test_generated_courses_are_delivered_through_the_real_step() -> None:
    for seed in FLOWN_SEEDS:
        for number in FLOWN_LEVELS:
            ram = until_play(endless_at(seed, number))
            presses = fly_course(ram, delivered)

            assert presses is not None and ram[MODE] == CLEAR, (seed, number)
            press(ram, "", ram[MODE_TIMER] + 1)
            assert word(ram, CLEARED) == number + 1 and ram[MODE] == INTRO, (seed, number)


def test_the_ramp_reaches_its_cap() -> None:
    def crowd(number: int) -> int:
        return sum(row.count(mark) for row in endless_course(1, number).rows for mark in "#^zudg")

    assert ramp(1, 4, 0) < ramp(1, 4, CAPPED_FROM) == ramp(1, 4, FAR_LEVEL)
    assert crowd(0) < crowd(CAPPED_FROM)
    assert endless_course(1, 0).width < endless_course(1, CAPPED_FROM).width == endless_course(1, FAR_LEVEL).width


def test_delivering_starts_the_next_generated_course() -> None:
    ram = until_play(endless_run(TITLE_WAIT))
    seed = word(ram, RUN_SEED)
    assert fly_course(ram, delivered) is not None
    press(ram, "", ram[MODE_TIMER] + 1)

    assert ram[MODE] == INTRO and cartridge.endless(bytes(ram)) and cartridge.level(bytes(ram)) == 1
    assert current_course(ram) is endless_course(seed, 1) and not cartridge.won(bytes(ram))


def test_the_last_balloon_ends_the_run_and_start_returns_to_the_title() -> None:
    ram = until_play(endless_at(FLOWN_SEEDS[0], SEA_LEVEL))
    ram[LIVES] = 1
    course = current_course(ram)
    thorn = next(spot for spot, mark in enumerate(course.grid) if mark == THORN)
    set_word(ram, BALLOON_X, (thorn % course.width * TILE + TILE // 2) * SUBPIXELS)
    set_word(ram, BALLOON_Y, (thorn // course.width * TILE + TILE // 2) * SUBPIXELS)
    for _ in range(LOSS_LIMIT):
        if ram[MODE] == OVER:
            break
        press(ram, "", 1)

    over = bytes(ram)
    assert ram[MODE] == OVER and cartridge.endless(over) and not cartridge.won(over)
    assert cartridge.level(over) == word(ram, CLEARED)
    tap(ram, "START")
    assert ram[MODE] == OVER
    press(ram, "", ram[MODE_TIMER])
    tap(ram, "START")
    assert ram[MODE] == TITLE and ram[UNLOCKED] == 1 and not cartridge.endless(bytes(ram))
