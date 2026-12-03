from retrospeedlab.games.shared.ram import set_triple, set_word, triple, word
from retrospeedlab.games.tiltknight.ball import place_ball
from retrospeedlab.games.tiltknight.bell import wake_bell
from retrospeedlab.games.tiltknight.codes import (
    CONFETTI,
    DROP,
    DUST,
    FANFARE,
    FELL,
    FINALE,
    GLINT,
    INTRO,
    LIFT,
    LIFTED,
    MUSIC,
    PLUNGE,
)
from retrospeedlab.games.tiltknight.effects import burst, shake, signal
from retrospeedlab.games.tiltknight.layout import (
    BELL_X,
    BUMPER_FLASH,
    BUMPER_SLOTS,
    CLEARED,
    DROPS,
    FLOOR,
    FLOOR_LIT,
    FLOOR_SPLITS,
    LIFT_CALLED,
    LIT,
    MODE,
    MODE_TIMER,
    PLUNGER,
    SPLIT_SIZE,
    SPLIT_START,
    TIER,
    TIMER,
    TOP_FLOOR,
)
from retrospeedlab.games.tiltknight.stage import at_belfry, current_table, in_endless
from retrospeedlab.games.tiltknight.tables import BELFRY_FLOOR
from retrospeedlab.games.tiltknight.tuning import (
    BELL_Y,
    COUNT_LIMIT,
    DROP_FRAMES,
    DROP_VX,
    DROP_X,
    DROP_Y,
    FINALE_FRAMES,
    INTRO_FRAMES,
    LIFT_FRAMES,
    PLUNGER_X,
    PLUNGER_Y,
    SHAKE_FRAMES,
)

FINALE_SHAKE = 24


def switch(ram: bytearray, mode: int, frames: int) -> None:
    ram[MODE], ram[MODE_TIMER] = mode, frames


def cue(ram: bytearray, mode: int, frames: int) -> None:
    switch(ram, mode, frames)
    signal(ram, MUSIC)


def seat(ram: bytearray, frames: int) -> None:
    ram[PLUNGER] = 0
    place_ball(ram, (PLUNGER_X, PLUNGER_Y), (0, 0))
    switch(ram, PLUNGE, frames)


def serve_drop(ram: bytearray) -> None:
    place_ball(ram, (DROP_X, DROP_Y), (DROP_VX, 0))


def begin_floor(ram: bytearray) -> None:
    ram[LIT] = 0 if in_endless(ram) else ram[FLOOR_LIT + ram[FLOOR]]
    ram[TIER], ram[LIFT_CALLED] = current_table(ram).tier, 0
    ram[BUMPER_FLASH : BUMPER_FLASH + BUMPER_SLOTS] = bytes(BUMPER_SLOTS)
    serve_drop(ram)
    cue(ram, INTRO, INTRO_FRAMES)


def climb(ram: bytearray) -> None:
    if in_endless(ram):
        set_word(ram, CLEARED, min(COUNT_LIMIT, word(ram, CLEARED) + 1))
        begin_floor(ram)
        return
    ram[FLOOR_LIT + ram[FLOOR]] = ram[LIT]
    ram[FLOOR] += 1
    if ram[FLOOR] > ram[TOP_FLOOR]:
        ram[TOP_FLOOR] = ram[FLOOR]
        set_triple(ram, SPLIT_START, triple(ram, TIMER))
        if at_belfry(ram):
            wake_bell(ram)
    begin_floor(ram)


def record_split(ram: bytearray) -> None:
    if in_endless(ram) or ram[FLOOR] != ram[TOP_FLOOR]:
        return
    split = triple(ram, TIMER) - triple(ram, SPLIT_START)
    set_triple(ram, FLOOR_SPLITS + min(ram[FLOOR], BELFRY_FLOOR) * SPLIT_SIZE, split)


def lifted(ram: bytearray) -> None:
    record_split(ram)
    signal(ram, LIFTED)
    switch(ram, LIFT, LIFT_FRAMES)


def drained(ram: bytearray, spot: tuple[int, int]) -> None:
    set_word(ram, DROPS, min(COUNT_LIMIT, word(ram, DROPS) + 1))
    burst(ram, spot, DUST, 8, 2)
    shake(ram, SHAKE_FRAMES)
    signal(ram, FELL)
    switch(ram, DROP, DROP_FRAMES)


def fall(ram: bytearray) -> None:
    if in_endless(ram) or not ram[FLOOR]:
        seat(ram, 0)
        signal(ram, MUSIC)
        return
    ram[FLOOR_LIT + ram[FLOOR]] = ram[LIT]
    ram[FLOOR] -= 1
    begin_floor(ram)


def bell_fallen(ram: bytearray) -> None:
    record_split(ram)
    spot = ram[BELL_X], BELL_Y
    burst(ram, spot, GLINT, 16, 4)
    burst(ram, spot, CONFETTI, 12, 3)
    shake(ram, FINALE_SHAKE)
    signal(ram, FANFARE)
    switch(ram, FINALE, FINALE_FRAMES)
