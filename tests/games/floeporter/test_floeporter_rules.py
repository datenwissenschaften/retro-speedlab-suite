from retrospeedlab.games.floeporter import cartridge
from retrospeedlab.games.floeporter.board import crates, kind, stuck
from retrospeedlab.games.floeporter.codes import CLEAR, DOCK, ICE, PAR_BANNER, PLAY, WALKABLE, WATER
from retrospeedlab.games.floeporter.floes import FIRST_FLOE, FLOES
from retrospeedlab.games.floeporter.layout import (
    BANNER,
    GRID,
    HISTORY,
    LOCK,
    MODE,
    MOVES,
    PARS_MET,
    PORTER,
    REFUSED,
    RESTART_HOLD,
    TIMER,
    UNDOS,
)
from retrospeedlab.games.floeporter.room import Plan, build_room
from retrospeedlab.games.floeporter.tuning import CELLS, COLUMNS, MOVE_LIMIT, RESTART_FRAMES
from retrospeedlab.games.shared.ram import triple, word
from tests.games.floeporter.helpers import playing, press, tap, until_play
from tests.games.floeporter.pilot import walk
from tests.games.floeporter.solver import by_moves, solve

SETTLE = 60


def staged(plan: Plan) -> bytearray:
    ram = playing()
    room = build_room(plan, 0)
    ram[GRID : GRID + CELLS] = room.cells
    ram[PORTER] = room.porter
    return ram


def settle(ram: bytearray) -> None:
    for _ in range(SETTLE):
        if not ram[LOCK]:
            return
        press(ram, "", 1)


def board(ram: bytearray) -> bytes:
    return bytes(ram[GRID : GRID + CELLS]) + bytes((ram[PORTER],))


def test_a_pushed_crate_slides_until_something_stops_it() -> None:
    ram = staged(("@o....#",))
    start = ram[PORTER]
    press(ram, "RIGHT", 1)
    settle(ram)

    assert crates(ram) == [start + 5] and ram[PORTER] == start + 1 and ram[MOVES] == 1


def test_snow_and_docks_stop_a_sliding_crate() -> None:
    for plan in (("@o..:...",), ("@o..x...",)):
        ram = staged(plan)
        start = ram[PORTER]
        press(ram, "RIGHT", 1)

        assert crates(ram) == [start + 4], plan


def test_a_crate_against_a_ridge_another_crate_or_the_sea_never_moves() -> None:
    for plan in (("@o#",), ("@oo.",), ("@o",), ("@o~.",)):
        ram = staged(plan)
        before = board(ram)
        press(ram, "RIGHT", 1)

        assert board(ram) == before and ram[MOVES] == 0, plan


def test_the_porter_never_walks_into_the_sea_a_ridge_or_open_water() -> None:
    ram = staged(("~@#",))
    before = board(ram)
    for names in ("LEFT", "RIGHT", "UP", "DOWN"):
        tap(ram, names)

    assert board(ram) == before and ram[MOVES] == 0


def test_thin_ice_cracks_behind_the_porter_and_traps_her() -> None:
    ram = staged(("@--",))
    start = ram[PORTER]
    press(ram, "RIGHT", 1)
    settle(ram)
    press(ram, "RIGHT", 1)
    settle(ram)

    assert ram[PORTER] == start + 2 and kind(ram, start + 1) == WATER and kind(ram, start) == ICE
    press(ram, "LEFT", 1)
    assert ram[PORTER] == start + 2 and stuck(ram)


def test_a_crate_left_behind_a_cracked_bridge_is_stuck() -> None:
    ram = staged((".o@-...", "x.. ..."))
    assert not stuck(ram)
    for _ in range(2):
        press(ram, "RIGHT", 1)
        settle(ram)

    assert kind(ram, ram[PORTER] - 1) == WATER and stuck(ram)


def test_a_room_clears_only_when_every_crate_rests_on_a_dock() -> None:
    open_dock = staged(("@o..x", ".....", "o...."))
    press(open_dock, "RIGHT", 1)
    press(open_dock, "", SETTLE)
    single = staged(("@o..x",))
    press(single, "RIGHT", 1)
    press(single, "", SETTLE // 2)

    assert open_dock[MODE] == PLAY and single[MODE] == CLEAR


def test_undo_restores_the_last_state_and_the_clock_keeps_running() -> None:
    ram = playing()
    before, clock = board(ram), triple(ram, TIMER)
    plan = solve(FIRST_FLOE[0], by_moves)
    assert plan is not None
    walk(ram, plan[:1])
    tap(ram, "A")

    assert board(ram) == before and ram[MOVES] == 0 and word(ram, UNDOS) == 1
    assert triple(ram, TIMER) > clock and ram[LOCK]


def test_undo_on_a_fresh_room_changes_nothing() -> None:
    ram = playing()
    before = board(ram)
    tap(ram, "A")

    assert board(ram) == before and word(ram, UNDOS) == 0


def test_holding_b_restarts_the_room() -> None:
    ram = playing()
    plan = solve(FIRST_FLOE[0], by_moves)
    assert plan is not None
    walk(ram, plan[:3])
    settle(ram)
    moved = board(ram)
    press(ram, "B", RESTART_FRAMES - 1)
    assert board(ram) == moved and ram[RESTART_HOLD] == RESTART_FRAMES - 1
    press(ram, "B", 1)

    assert ram[MOVES] == 0 and bytes(ram[GRID : GRID + CELLS]) == FIRST_FLOE[0].cells
    assert ram[PORTER] == FIRST_FLOE[0].porter


def test_the_move_counter_stops_at_its_limit() -> None:
    ram = staged(("@.....",))
    ram[MOVES] = MOVE_LIMIT
    start = ram[PORTER]
    press(ram, "RIGHT", 1)

    assert ram[MOVES] == MOVE_LIMIT and ram[PORTER] == start and ram[REFUSED]
    assert ram[HISTORY + MOVE_LIMIT] == 0


def test_a_tap_during_a_slide_runs_once_the_slide_ends() -> None:
    ram = staged((".......", "@o.....", "......."))
    start = ram[PORTER]
    press(ram, "RIGHT", 1)
    tap(ram, "UP")
    settle(ram)
    press(ram, "", 1)

    assert ram[PORTER] == start + 1 - COLUMNS and ram[MOVES] == 2


def test_a_room_at_par_raises_the_par_banner() -> None:
    ram = playing()
    plan = solve(FIRST_FLOE[0], by_moves)
    assert plan is not None and len(plan) == FIRST_FLOE[0].par
    walk(ram, plan)
    settle(ram)
    press(ram, "", 1)

    assert ram[MODE] == CLEAR and ram[BANNER] == PAR_BANNER and ram[PARS_MET] == 1
    assert cartridge.level(bytes(until_play(ram))) == 0 and ram[MOVES] == 0


def test_every_campaign_room_has_a_dock_for_every_crate() -> None:
    for floe in FLOES:
        for room in floe.rooms:
            ram = bytearray(GRID + CELLS)
            ram[GRID:] = room.cells
            docks = sum(1 for index in range(CELLS) if kind(ram, index) == DOCK)
            assert len(crates(ram)) == docks > 0 and kind(ram, room.porter) in WALKABLE, floe.name


def test_the_first_floe_pars_are_the_fewest_moves() -> None:
    for room in FIRST_FLOE:
        plan = solve(room, by_moves)
        assert plan is not None and len(plan) == room.par
