from retrospeedlab.games.floeporter import cartridge
from retrospeedlab.games.floeporter.board import crates, kind, solved
from retrospeedlab.games.floeporter.codes import DOCK, FINALE, INTRO, MELT, OVER, PLAY, THIN, TITLE, WIN
from retrospeedlab.games.floeporter.endless_rooms import CAPPED_FROM, CRATES_CAP, crate_count, endless_build, room_width
from retrospeedlab.games.floeporter.layout import (
    CLEARED,
    GRID,
    MODE,
    MODE_TIMER,
    PREVIOUS_BUTTONS,
    RUN_SEED,
    THAW,
    UNLOCKED,
)
from retrospeedlab.games.floeporter.stage import current_room
from retrospeedlab.games.floeporter.transitions import begin_room
from retrospeedlab.games.floeporter.tuning import CELLS, MELT_FRAMES, MOVE_LIMIT, WIN_HOLD_FRAMES
from retrospeedlab.games.shared.ram import Memory, set_word, word
from tests.games.floeporter.helpers import FULL_RUN, NOTHING, booted, full_run, press, replay, tap, until_play
from tests.games.floeporter.pilot import fly, walk
from tests.games.floeporter.solver import board_of

SEEDS = (0x0000, 0x0001, 0x1D2B, 0x2F00, 0x4242, 0x5A5A, 0x7FFF, 0x8001, 0xA5A5, 0xC0DE, 0xF00D, 0xFFFF)
LEVELS = range(CAPPED_FROM + 14)
STEPPED_SEEDS = SEEDS[:3]
STEPPED_LEVELS = (0, CAPPED_FROM // 3, CAPPED_FROM, CAPPED_FROM + 7)
TITLE_WAIT = 30
WATCHED_FRAMES = 1800
LEVEL_LIMIT = 20000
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
    begin_room(ram)
    return until_play(ram)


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
    assert current_room(ram) == endless_build(word(ram, RUN_SEED), 0)[0]


def test_start_on_the_unlocked_title_still_starts_the_campaign() -> None:
    ram = booted(True)
    press(ram, "START", 1)

    assert ram[MODE] == INTRO and not cartridge.endless(bytes(ram))


def test_the_same_seed_and_inputs_replay_the_same_run() -> None:
    ram = endless_run(TITLE_WAIT)
    presses = fly(ram, lambda now: word(now, CLEARED) == 2, LEVEL_LIMIT)
    copies = [endless_run(TITLE_WAIT) for _ in range(2)]
    for copy in copies:
        for names in presses:
            press(copy, names, 1)

    assert copies[0] == copies[1] == ram


def test_different_waits_give_different_seeds_and_rooms() -> None:
    seeds = {word(endless_run(wait), RUN_SEED) for wait in range(TITLE_WAIT, TITLE_WAIT + DIFFERENT_WAITS)}
    rooms = {endless_build(seed, number)[0] for seed in seeds for number in (CAPPED_FROM // 2, CAPPED_FROM)}

    assert len(seeds) == DIFFERENT_WAITS
    assert len(rooms) >= DIFFERENT_WAITS


def test_every_generated_room_is_solved_by_its_own_solution() -> None:
    checked = 0
    for seed in SEEDS:
        for number in LEVELS:
            room, solution = endless_build(seed, number)
            board = board_of(room)
            assert not solved(board) and len(crates(board)) == crate_count(number), (seed, number)
            docks = sum(1 for index in range(CELLS) if kind(board, index) == DOCK)
            assert docks == len(crates(board)) and room.par == len(solution) < MOVE_LIMIT, (seed, number)
            checked += 1

    assert checked >= 300


def test_generated_rooms_are_solved_through_the_real_step() -> None:
    for seed in STEPPED_SEEDS:
        for number in STEPPED_LEVELS:
            ram = endless_at(seed, number)
            walk(ram, endless_build(seed, number)[1])
            until_play(ram)

            assert word(ram, CLEARED) == number + 1 and ram[MODE] == PLAY, (seed, number)


def test_the_ramp_reaches_its_cap() -> None:
    easy, hard = endless_build(SEEDS[0], 0)[0], endless_build(SEEDS[0], CAPPED_FROM)[0]
    thin = [sum(1 for cell in room.cells if cell == THIN) for room in (easy, hard)]

    assert crate_count(0) < crate_count(CAPPED_FROM) == CRATES_CAP == crate_count(CAPPED_FROM + 40)
    assert room_width(0) < room_width(CAPPED_FROM) == room_width(CAPPED_FROM + 40)
    assert easy.par < hard.par and thin[0] <= thin[1]


def test_clearing_a_room_starts_the_next_generated_one() -> None:
    ram = endless_run(TITLE_WAIT)
    seed = word(ram, RUN_SEED)
    fly(ram, lambda now: word(now, CLEARED) == 1, LEVEL_LIMIT)

    assert ram[MODE] == INTRO and cartridge.endless(bytes(ram)) and cartridge.level(bytes(ram)) == 1
    assert current_room(ram) == endless_build(seed, 1)[0] and not cartridge.won(bytes(ram))
    assert bytes(ram[GRID : GRID + CELLS]) == endless_build(seed, 1)[0].cells


def test_the_thaw_melts_the_floe_and_start_returns_to_the_title() -> None:
    ram = until_play(endless_run(TITLE_WAIT))
    set_word(ram, THAW, 2)
    press(ram, "", 2)

    melted = bytes(ram)
    assert ram[MODE] == MELT and cartridge.endless(melted) and not cartridge.won(melted)
    press(ram, "", MELT_FRAMES)
    assert ram[MODE] == OVER and cartridge.level(bytes(ram)) == word(ram, CLEARED) == 0
    tap(ram, "START")
    assert ram[MODE] == OVER
    press(ram, "", ram[MODE_TIMER])
    tap(ram, "START")
    assert ram[MODE] == TITLE and ram[UNLOCKED] == 1 and not cartridge.endless(bytes(ram))
