from retrospeedlab.games.drumfort.assault import begin_waves, stage_of, update_waves, waves_done
from retrospeedlab.games.drumfort.controls import update_controls
from retrospeedlab.games.drumfort.drum import tick_drum
from retrospeedlab.games.drumfort.foes import update_foes
from retrospeedlab.games.drumfort.garrison import update_garrison
from retrospeedlab.games.drumfort.layout import (
    BOSS_DOWN,
    CARD,
    COGS,
    CURSOR_COLUMN,
    CURSOR_LANE,
    LOCKS,
    PROGRESS,
    SPIN_TIMER,
    STAGE_STATE,
    STAGE_STATE_END,
    TURN,
    TURN_TIMER,
)
from retrospeedlab.games.drumfort.roster import any_foes
from retrospeedlab.games.drumfort.shots import update_shots
from retrospeedlab.games.drumfort.tuning import START_LOCKS
from retrospeedlab.games.shared.ram import Memory, set_word

START_LANE, START_COLUMN = 2, 1


def begin_stage(ram: bytearray) -> None:
    ram[STAGE_STATE:STAGE_STATE_END] = bytes(STAGE_STATE_END - STAGE_STATE)
    set_word(ram, COGS, stage_of(ram).cogs)
    set_word(ram, PROGRESS, 0)
    ram[CURSOR_LANE], ram[CURSOR_COLUMN], ram[CARD] = START_LANE, START_COLUMN, 0
    ram[TURN], ram[TURN_TIMER], ram[SPIN_TIMER] = 0, 0, 0
    ram[LOCKS], ram[BOSS_DOWN] = START_LOCKS, 0
    begin_waves(ram)


def update_world(ram: bytearray, held: int, pressed: int) -> None:
    update_controls(ram, held, pressed)
    tick_drum(ram)
    update_waves(ram)
    update_garrison(ram)
    update_shots(ram)
    update_foes(ram)


def stage_cleared(ram: Memory) -> bool:
    return waves_done(ram) and not any_foes(ram)
