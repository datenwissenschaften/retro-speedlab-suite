from retrospeedlab.games.shared.ram import word
from retrospeedlab.games.sluicewell import cartridge
from retrospeedlab.games.sluicewell.bag import next_kind, shuffle_in
from retrospeedlab.games.sluicewell.codes import EMPTY, FALLING, IDLE, INTRO, JAM, RUBBLE, SLUICE_BANNER, TITLE, WIN
from retrospeedlab.games.sluicewell.layout import (
    ACTIVE,
    BANNER,
    BUFFER_DROP,
    BUFFER_SHIFT,
    BUFFER_TURN,
    JAMS,
    LOCK,
    MODE,
    ROWS_CLEARED,
    SLUICES,
    STONE,
    SURGE_TIMER,
    TOTAL_STONES,
    TURN_STATE,
    WATER,
    WELL,
)
from retrospeedlab.games.sluicewell.locks import FINAL_LOCK, LOCKS
from retrospeedlab.games.sluicewell.piece import place, stone_x, stone_y
from retrospeedlab.games.sluicewell.spawn import begin_lock, spawn_stone
from retrospeedlab.games.sluicewell.stones import STONE_KINDS, spawn_column
from retrospeedlab.games.sluicewell.tuning import (
    COLUMNS,
    ENTRY_FRAMES,
    JAM_FRAMES,
    MAX_WATER,
    NOTCHES_PER_ROW,
    ROW_ENTRY_FRAMES,
    ROWS,
    SHIFT_DELAY,
    SHIFT_REPEAT,
    SINK_FRAMES,
    WIN_HOLD_FRAMES,
)
from retrospeedlab.games.sluicewell.well import RUBBLE_MARK
from retrospeedlab.games.speedrun.routes import load_route, route_frames
from tests.games.sluicewell.helpers import FULL_RUN, NOTHING, full_run, playing, press, tap

ROD, ELBOW = 0, 1
UPRIGHT = 1
SETTLE_LIMIT = 600
SINKING_FRAMES = 30
SPAWN_ROOM = 4
HALF_RUN = 2


def cell(ram: bytearray, x: int, y: int) -> int:
    return ram[WELL + y * COLUMNS + x]


def board(rows: dict[int, str], water: int) -> bytearray:
    ram = playing()
    ram[WELL : WELL + ROWS * COLUMNS] = bytes(ROWS * COLUMNS)
    for y, pattern in rows.items():
        for x, mark in enumerate(pattern):
            ram[WELL + y * COLUMNS + x] = RUBBLE if mark == RUBBLE_MARK else EMPTY
    ram[WATER] = water
    return ram


def hold(ram: bytearray, kind: int, turn: int, spot: tuple[int, int]) -> None:
    ram[STONE], ram[TURN_STATE], ram[ACTIVE] = kind, turn, FALLING
    place(ram, *spot)


def drop(ram: bytearray) -> None:
    stones = word(ram, TOTAL_STONES)
    tap(ram, "UP")
    for _ in range(SETTLE_LIMIT):
        if word(ram, TOTAL_STONES) != stones:
            return
        cartridge.step(ram, NOTHING)
    raise AssertionError("The stone never settled")


def test_a_plunge_through_air_lands_the_stone_on_the_same_frame() -> None:
    ram = board({}, 0)
    press(ram, "UP", 1)

    assert word(ram, TOTAL_STONES) == 1
    assert any(cell(ram, x, ROWS - 1) != EMPTY for x in range(COLUMNS))


def test_a_plunge_through_water_sinks_one_row_every_few_frames() -> None:
    ram = board({}, MAX_WATER)
    top = stone_y(ram)
    press(ram, "UP", 1)
    press(ram, "", SINKING_FRAMES - 1)

    assert stone_y(ram) - top == SINKING_FRAMES // SINK_FRAMES
    assert word(ram, TOTAL_STONES) == 0


def test_a_stone_that_lands_in_water_crumbles_into_the_gaps_below() -> None:
    gaps = {ROWS - 1: "####.###.#"}
    wet, dry = board(gaps, MAX_WATER), board(gaps, 0)
    for ram in (wet, dry):
        hold(ram, ROD, 0, (3, -1))
        drop(ram)

    assert [cell(wet, x, y) for x, y in ((4, ROWS - 1), (3, ROWS - 2), (5, ROWS - 2))] == [ROD + 1] * 3
    assert cell(dry, 4, ROWS - 1) == EMPTY and cell(dry, 4, ROWS - 2) == ROD + 1


def test_three_rows_at_once_open_the_sluice_and_drain_the_lock() -> None:
    ram = board({y: ".#########" for y in range(ROWS - 3, ROWS)}, MAX_WATER // 2)
    hold(ram, ROD, UPRIGHT, (-1, 0))
    drop(ram)

    assert ram[ROWS_CLEARED] == 3 and ram[WATER] == 0
    assert word(ram, SLUICES) == 1 and ram[BANNER] == SLUICE_BANNER


def test_a_single_row_drains_one_row_of_water_after_the_stone_raises_it() -> None:
    water = MAX_WATER // 2
    ram = board({ROWS - 1: ".#########"}, water)
    hold(ram, ROD, UPRIGHT, (-1, 0))
    drop(ram)

    assert ram[ROWS_CLEARED] == 1 and word(ram, SLUICES) == 0
    assert ram[WATER] == water + LOCKS[0].rise - NOTCHES_PER_ROW


def test_taps_during_a_sink_are_kept_for_the_next_stone() -> None:
    ram = board({}, MAX_WATER)
    tap(ram, "UP")
    for names in ("LEFT", "LEFT", "A"):
        tap(ram, names)
    assert (ram[BUFFER_TURN], ram[BUFFER_SHIFT]) == (1, 0xFE)
    for _ in range(SETTLE_LIMIT):
        if word(ram, TOTAL_STONES) and ram[ACTIVE] == FALLING:
            break
        cartridge.step(ram, NOTHING)

    assert stone_x(ram) == spawn_column(ram[STONE]) - 2 and ram[TURN_STATE] == 1
    assert (ram[BUFFER_TURN], ram[BUFFER_SHIFT], ram[BUFFER_DROP]) == (0, 0, 0)


def test_the_next_stone_enters_after_a_pause_that_a_cleared_row_lengthens() -> None:
    for rows, pause in (({}, ENTRY_FRAMES), ({ROWS - 1: ".#########"}, ROW_ENTRY_FRAMES)):
        ram = board(rows, 0)
        hold(ram, ROD, UPRIGHT, (-1, 0))
        press(ram, "UP", 1)
        press(ram, "", pause - 1)
        assert ram[ACTIVE] == IDLE
        press(ram, "", 1)

        assert ram[ACTIVE] == FALLING


def test_holding_a_direction_shifts_once_then_repeats() -> None:
    ram = board({}, 0)
    start = stone_x(ram)
    press(ram, "LEFT", SHIFT_DELAY)
    assert stone_x(ram) == start - 1
    press(ram, "LEFT", SHIFT_REPEAT + 1)

    assert stone_x(ram) == start - 3


def test_a_stone_that_cannot_enter_jams_the_lock_and_it_starts_over() -> None:
    ram = board({y: "#########." for y in range(1, ROWS)}, 0)
    hold(ram, ROD, 0, (3, -1))
    drop(ram)
    press(ram, "", ENTRY_FRAMES)
    assert ram[MODE] == JAM and ram[JAMS] == 1
    press(ram, "", JAM_FRAMES)

    assert ram[MODE] == INTRO and ram[LOCK] == 0 and ram[ROWS_CLEARED] == 0
    assert not any(ram[WELL : WELL + ROWS * COLUMNS])


def test_a_surge_lifts_a_rubble_row_with_one_gap() -> None:
    ram = playing()
    ram[LOCK] = FINAL_LOCK
    begin_lock(ram)
    spawn_stone(ram)
    ram[SURGE_TIMER] = 1
    debris = bytes(ram[WELL + (ROWS - 2) * COLUMNS : WELL + ROWS * COLUMNS])
    drop(ram)
    bottom = bytes(ram[WELL + (ROWS - 1) * COLUMNS : WELL + ROWS * COLUMNS])
    lifted = bytes(ram[WELL + (ROWS - 3) * COLUMNS : WELL + (ROWS - 1) * COLUMNS])

    assert bottom.count(RUBBLE) == COLUMNS - 1 and bottom.count(EMPTY) == 1
    assert all(lifted[index] == RUBBLE for index, mark in enumerate(debris) if mark == RUBBLE)


def test_the_bag_deals_every_stone_once_in_each_round() -> None:
    ram = playing()
    shuffle_in(ram, LOCKS[0].seed)

    for _ in range(3):
        assert sorted(next_kind(ram) for _ in range(STONE_KINDS)) == list(range(STONE_KINDS))


def test_every_campaign_lock_lays_debris_that_can_be_cleared() -> None:
    for lock in LOCKS:
        assert len(lock.debris) <= ROWS - SPAWN_ROOM and len(lock.name) <= 10
        for depth, pattern in enumerate(lock.debris):
            assert len(pattern) == COLUMNS and "." in pattern, lock.name
            for x, mark in enumerate(pattern):
                covered = any(row[x] == RUBBLE_MARK for row in lock.debris[:depth])
                assert mark == RUBBLE_MARK or not covered, (lock.name, depth, x)


def test_the_full_route_beats_the_game_without_a_jam() -> None:
    last = full_run()[-1]

    assert cartridge.won(last) and last[JAMS] == 0 and cartridge.level(last) == FINAL_LOCK


def test_a_savestate_resumes_the_same_run() -> None:
    frames = full_run()
    inputs = list(route_frames(load_route(FULL_RUN)))
    middle = len(frames) // HALF_RUN
    ram = bytearray(frames[middle])
    for buttons in inputs[middle + 1 :]:
        cartridge.step(ram, buttons)

    assert bytes(ram) == frames[-1]


def test_start_returns_to_the_title_only_after_the_win_screen_settles() -> None:
    ram = bytearray(full_run()[-1])
    while ram[MODE] != WIN:
        cartridge.step(ram, NOTHING)
    tap(ram, "START")
    assert ram[MODE] == WIN
    press(ram, "", WIN_HOLD_FRAMES)
    tap(ram, "START")

    assert ram[MODE] == TITLE
