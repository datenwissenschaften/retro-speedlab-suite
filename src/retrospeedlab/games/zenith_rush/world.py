from retrospeedlab.games.shared.ram import set_word, word
from retrospeedlab.games.zenith_rush.boss import begin_boss, reset_boss, update_boss
from retrospeedlab.games.zenith_rush.bullets import clear_bullets, update_bullets, update_lanes
from retrospeedlab.games.zenith_rush.codes import BIG_BOOM, DIE, DYING, LANCER, NO_BOSS
from retrospeedlab.games.zenith_rush.course import current_stage
from retrospeedlab.games.zenith_rush.effects import break_chain, shake, signal, spark
from retrospeedlab.games.zenith_rush.foe_moves import update_foes
from retrospeedlab.games.zenith_rush.foes import ENTRY_Y, spawn_foe
from retrospeedlab.games.zenith_rush.formations import LEFT_SIDE, RIGHT_SIDE
from retrospeedlab.games.zenith_rush.harm import update_reflections, update_shots
from retrospeedlab.games.zenith_rush.layout import (
    BOSS_STATE,
    CHAIN,
    CHAIN_TIMER,
    PARRY_COOLDOWN,
    PARRY_TIMER,
    SAFETY,
    SCROLL,
    SCROLL_SUB,
    SHIP_X,
    SHIP_Y,
    SPAWN_CURSOR,
    SPEED,
    STAGE_STATE,
    STAGE_STATE_END,
)
from retrospeedlab.games.zenith_rush.modes import switch
from retrospeedlab.games.zenith_rush.parry import guard, swing
from retrospeedlab.games.zenith_rush.ship import place_ship, scroll_speed, update_ship
from retrospeedlab.games.zenith_rush.tuning import DYING_FRAMES, RESPAWN_SAFETY, SCROLL_LIMIT, SHAKE_DEATH

SUB_PIXELS = 256


def begin_stage(ram: bytearray) -> None:
    ram[STAGE_STATE:STAGE_STATE_END] = bytes(STAGE_STATE_END - STAGE_STATE)
    set_word(ram, SCROLL, 0)
    ram[SCROLL_SUB], ram[SPAWN_CURSOR], ram[CHAIN], ram[CHAIN_TIMER] = 0, 0, 0, 0
    ram[PARRY_TIMER], ram[PARRY_COOLDOWN], ram[SAFETY] = 0, 0, 0
    reset_boss(ram)
    place_ship(ram)


def entry_y(kind: int, x: int, param: int) -> int:
    return param if kind == LANCER and x in (LEFT_SIDE, RIGHT_SIDE) else ENTRY_Y


def spawn_waves(ram: bytearray, distance: int) -> None:
    stage = current_stage(ram)
    while ram[SPAWN_CURSOR] < len(stage.waves) and stage.waves[ram[SPAWN_CURSOR]].distance <= distance:
        spawn = stage.waves[ram[SPAWN_CURSOR]]
        spawn_foe(ram, spawn.kind, spawn.x, entry_y(spawn.kind, spawn.x, spawn.param), spawn.param)
        ram[SPAWN_CURSOR] += 1
    if ram[BOSS_STATE] == NO_BOSS and distance >= stage.length:
        begin_boss(ram)


def advance_scroll(ram: bytearray) -> int:
    speed = scroll_speed(ram)
    set_word(ram, SPEED, speed)
    travelled = ram[SCROLL_SUB] + speed
    ram[SCROLL_SUB] = travelled % SUB_PIXELS
    pixels = travelled // SUB_PIXELS
    set_word(ram, SCROLL, min(SCROLL_LIMIT, word(ram, SCROLL) + pixels))
    return pixels


def crash(ram: bytearray) -> None:
    spark(ram, ram[SHIP_X], ram[SHIP_Y], BIG_BOOM)
    shake(ram, SHAKE_DEATH)
    signal(ram, DIE)
    break_chain(ram)
    clear_bullets(ram)
    ram[PARRY_TIMER] = 0
    switch(ram, DYING, DYING_FRAMES)


def respawn(ram: bytearray) -> None:
    place_ship(ram)
    ram[SAFETY] = RESPAWN_SAFETY


def update_world(ram: bytearray, held: int, pressed: int, piloted: bool) -> None:
    if piloted:
        update_ship(ram, held)
        swing(ram, pressed)
    scrolled = advance_scroll(ram)
    spawn_waves(ram, word(ram, SCROLL))
    update_foes(ram, scrolled)
    update_boss(ram)
    update_bullets(ram)
    update_lanes(ram)
    if piloted:
        guard(ram)
    update_reflections(ram)
    update_shots(ram)
