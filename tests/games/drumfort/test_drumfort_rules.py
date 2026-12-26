from retrospeedlab.games.drumfort import layout as at
from retrospeedlab.games.drumfort.assault import call_bonus
from retrospeedlab.games.drumfort.cast import DEFENDERS, FOES
from retrospeedlab.games.drumfort.codes import (
    CHEW,
    CORKER,
    DEFEATED,
    FERROX,
    GAME_OVER,
    NIBBLER,
    OUTRO,
    PLAY,
    SKIPPER,
    WIN,
    WINDER,
)
from retrospeedlab.games.drumfort.drum import lane_of_row, post, slot
from retrospeedlab.games.drumfort.flow import enter_stage
from retrospeedlab.games.drumfort.grid import LANES
from retrospeedlab.games.drumfort.harm import damage
from retrospeedlab.games.drumfort.modes import switch
from retrospeedlab.games.drumfort.roster import foe_x, table_full
from retrospeedlab.games.drumfort.stages import FINAL_LEVEL, STAGES
from retrospeedlab.games.drumfort.tuning import (
    DEFEATED_FRAMES,
    GATE_X,
    HOP_EVERY,
    HOP_FRAMES,
    SPAWN_X,
    SPIN_FRAMES,
    START_LOCKS,
    TURN_FRAMES,
)
from retrospeedlab.games.shared.ram import set_word, word
from tests.games.drumfort.bench import lone_foe, press, started, tap

START_LANE, START_COLUMN = 2, 1
NEAR_GATE = GATE_X + 8
HOLD_FRAMES = 30


def test_start_opens_stage_one_with_full_locks_and_cogs() -> None:
    ram = started()
    assert (ram[at.MODE], ram[at.LEVEL], ram[at.LOCKS]) == (PLAY, 0, START_LOCKS)
    assert word(ram, at.COGS) == STAGES[0].cogs
    assert (ram[at.CURSOR_LANE], ram[at.CURSOR_COLUMN]) == (START_LANE, START_COLUMN)


def test_planting_spends_cogs_on_the_row_facing_the_cursor() -> None:
    ram = started()
    tap(ram, "A")
    assert word(ram, at.COGS) == STAGES[0].cogs - DEFENDERS[WINDER].cost
    assert ram[post(ram, START_LANE, START_COLUMN) + at.DEFENDER_KIND] == WINDER


def test_a_taken_socket_or_an_empty_purse_is_refused() -> None:
    ram = started()
    tap(ram, "A")
    tap(ram, "A")
    assert word(ram, at.COGS) == STAGES[0].cogs - DEFENDERS[WINDER].cost
    assert ram[at.DENY]
    set_word(ram, at.COGS, 0)
    tap(ram, "RIGHT")
    tap(ram, "A")
    assert not ram[post(ram, START_LANE, START_COLUMN + 1) + at.DEFENDER_KIND]


def test_turning_swings_every_row_one_lane() -> None:
    ram = started()
    tap(ram, "A")
    row = START_LANE
    tap(ram, "B+DOWN")
    assert lane_of_row(ram, row) == START_LANE + 1
    assert ram[slot(row, START_COLUMN) + at.DEFENDER_KIND] == WINDER
    press(ram, "", TURN_FRAMES)
    tap(ram, "B+UP")
    assert lane_of_row(ram, row) == START_LANE


def test_an_early_call_pays_for_the_time_left() -> None:
    ram = started()
    bonus = call_bonus(ram)
    cogs = word(ram, at.COGS)
    press(ram, "START", 1)
    assert ram[at.WAVE] == 1
    assert word(ram, at.COGS) == cogs + bonus
    assert bonus > 0


def test_three_breaches_break_the_gate() -> None:
    ram = started()
    for lock in range(START_LOCKS):
        lone_foe(ram, NIBBLER, lock, NEAR_GATE)
        press(ram, "", NEAR_GATE)
        assert ram[at.LOCKS] == START_LOCKS - lock - 1
    assert ram[at.MODE] == GAME_OVER


def test_a_chewing_foe_holds_on_while_the_drum_turns() -> None:
    ram = started()
    tap(ram, "A")
    foe = lone_foe(ram, NIBBLER, START_LANE, 70)
    press(ram, "", 30)
    assert ram[foe + at.FOE_STATE] == CHEW
    held_at = foe_x(ram, foe)
    tap(ram, "B+DOWN")
    press(ram, "", TURN_FRAMES - 3)
    assert foe_x(ram, foe) == held_at
    press(ram, "", 30)
    assert foe_x(ram, foe) < held_at


def test_a_corker_pops_a_nibbler_for_scrap() -> None:
    ram = started()
    tap(ram, "SELECT")
    tap(ram, "A")
    assert ram[post(ram, START_LANE, START_COLUMN) + at.DEFENDER_KIND] == CORKER
    cogs = word(ram, at.COGS)
    lone_foe(ram, NIBBLER, START_LANE, 140)
    press(ram, "", 300)
    assert word(ram, at.KILLS) == 1
    assert word(ram, at.COGS) == cogs + FOES[NIBBLER].scrap


def test_a_kill_during_a_spin_pays_double() -> None:
    ram = started()
    foe = lone_foe(ram, NIBBLER, START_LANE, 140)
    ram[at.SPIN_TIMER] = SPIN_FRAMES
    cogs = word(ram, at.COGS)
    damage(ram, foe, FOES[NIBBLER].hp, True)
    assert word(ram, at.COGS) == cogs + 2 * FOES[NIBBLER].scrap
    assert word(ram, at.SPINS) == 1


def test_skippers_hop_off_the_edge_lane() -> None:
    ram = started()
    foe = lone_foe(ram, SKIPPER, 0, 240)
    press(ram, "", HOP_EVERY + HOP_FRAMES + 1)
    assert ram[foe + at.FOE_LANE] == 1


def test_felling_ferrox_wins_the_game() -> None:
    ram = started()
    ram[at.LEVEL] = FINAL_LEVEL
    enter_stage(ram)
    switch(ram, PLAY, 0)
    boss = lone_foe(ram, FERROX, START_LANE, 200)
    damage(ram, boss, FOES[FERROX].hp, True)
    press(ram, "", 1)
    assert ram[at.MODE] == DEFEATED
    press(ram, "", DEFEATED_FRAMES)
    assert ram[at.MODE] == OUTRO
    press(ram, "A", 1)
    assert ram[at.MODE] == WIN


def full_table(ram: bytearray) -> None:
    for index in range(at.FOE_SLOTS):
        lone_foe(ram, NIBBLER, index % LANES, SPAWN_X)


def test_a_full_foe_table_holds_the_next_spawn_until_a_slot_frees() -> None:
    ram = started()
    full_table(ram)
    press(ram, "START", 1)
    press(ram, "", HOLD_FRAMES)
    assert ram[at.WAVE] == 1 and ram[at.SPAWN_CURSOR] == 0
    ram[at.FOES + at.FOE_KIND] = 0
    press(ram, "", 1)
    assert ram[at.SPAWN_CURSOR] == 1 and ram[at.FOES + at.FOE_KIND] == NIBBLER


def test_ferrox_calls_no_crew_into_a_full_foe_table() -> None:
    ram = started()
    ram[at.LEVEL] = FINAL_LEVEL
    enter_stage(ram)
    switch(ram, PLAY, 0)
    boss = lone_foe(ram, FERROX, START_LANE, 200)
    for index in range(at.FOE_SLOTS - 1):
        lone_foe(ram, NIBBLER, index % LANES, SPAWN_X)
    damage(ram, boss, FOES[FERROX].hp // 2, True)
    press(ram, "", 1)
    assert ram[boss + at.FOE_PHASE] == 1 and table_full(ram)
