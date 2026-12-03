from retrospeedlab.games.drumfort.codes import CALL_POP, CALLED, FINAL_BANNER, HORN, WAVE_BANNER
from retrospeedlab.games.drumfort.effects import add_cogs, banner, popup, signal
from retrospeedlab.games.drumfort.endless import current_stage, endless
from retrospeedlab.games.drumfort.layout import CALLS, COUNTDOWN, LEVEL, SPAWN_CURSOR, SPAWN_TIMER, WAVE
from retrospeedlab.games.drumfort.roster import spawn_at_gate, table_full
from retrospeedlab.games.drumfort.stages import STAGES, Stage
from retrospeedlab.games.drumfort.tuning import CALL_DIVISOR
from retrospeedlab.games.shared.ram import Memory, set_word, word

CALL_POP_X, CALL_POP_Y = 128, 214


def stage_of(ram: Memory) -> Stage:
    return current_stage(ram) if endless(ram) else STAGES[ram[LEVEL]]


def spawning(ram: Memory) -> bool:
    return ram[WAVE] > 0 and ram[SPAWN_CURSOR] < len(stage_of(ram).waves[ram[WAVE] - 1].spawns)


def waiting(ram: Memory) -> bool:
    return not spawning(ram) and ram[WAVE] < len(stage_of(ram).waves)


def waves_done(ram: Memory) -> bool:
    return not spawning(ram) and ram[WAVE] == len(stage_of(ram).waves)


def call_bonus(ram: Memory) -> int:
    return word(ram, COUNTDOWN) // CALL_DIVISOR


def begin_waves(ram: bytearray) -> None:
    ram[WAVE], ram[SPAWN_CURSOR], ram[SPAWN_TIMER] = 0, 0, 0
    set_word(ram, COUNTDOWN, stage_of(ram).first_rest)


def start_wave(ram: bytearray) -> None:
    ram[WAVE] += 1
    ram[SPAWN_CURSOR], ram[SPAWN_TIMER] = 0, 1
    set_word(ram, COUNTDOWN, 0)
    final = ram[WAVE] == len(stage_of(ram).waves)
    banner(ram, FINAL_BANNER if final else WAVE_BANNER, ram[WAVE])
    signal(ram, HORN)


def call_wave(ram: bytearray) -> bool:
    if not waiting(ram):
        return False
    bonus = call_bonus(ram)
    add_cogs(ram, bonus)
    popup(ram, CALL_POP_X, CALL_POP_Y, bonus, CALL_POP)
    ram[CALLS] = min(0xFF, ram[CALLS] + 1)
    signal(ram, CALLED)
    start_wave(ram)
    return True


def release_spawn(ram: bytearray) -> None:
    if table_full(ram):
        return
    spawns = stage_of(ram).waves[ram[WAVE] - 1].spawns
    spawn = spawns[ram[SPAWN_CURSOR]]
    spawn_at_gate(ram, spawn.kind, spawn.lane)
    ram[SPAWN_CURSOR] += 1
    if ram[SPAWN_CURSOR] < len(spawns):
        ram[SPAWN_TIMER] = spawns[ram[SPAWN_CURSOR]].gap
        return
    if ram[WAVE] < len(stage_of(ram).waves):
        set_word(ram, COUNTDOWN, stage_of(ram).rest)


def update_waves(ram: bytearray) -> None:
    if spawning(ram):
        ram[SPAWN_TIMER] = max(0, ram[SPAWN_TIMER] - 1)
        if not ram[SPAWN_TIMER]:
            release_spawn(ram)
        return
    if not waiting(ram):
        return
    set_word(ram, COUNTDOWN, max(0, word(ram, COUNTDOWN) - 1))
    if not word(ram, COUNTDOWN):
        start_wave(ram)
