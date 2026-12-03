from retrospeedlab.games.quilt_night.cloth import store_bits
from retrospeedlab.games.quilt_night.codes import (
    CLEAR,
    CONFETTI,
    DONE,
    FANFARE,
    FINALE,
    FLUFF,
    HURT,
    INTRO,
    LOST,
    MUSIC,
    PLAY,
    STAR,
)
from retrospeedlab.games.quilt_night.effects import burst, shake, signal
from retrospeedlab.games.quilt_night.fliers import place_flier
from retrospeedlab.games.quilt_night.layout import (
    CLEARED,
    CLOTH_BYTES,
    DEATH,
    DUST_TIMER,
    FLIER_SIZE,
    FLIER_SLOTS,
    FLIERS,
    FRESH,
    LEVEL,
    LIVES,
    MISHAPS,
    MODE,
    MODE_TIMER,
    QUILT_SPLITS,
    SAFE_TIMER,
    SEWN,
    SNARL_NEXT,
    SPLIT_SIZE,
    SPLIT_START,
    STITCHING,
    TIMER,
)
from retrospeedlab.games.quilt_night.needle import needle_spot, place_needle
from retrospeedlab.games.quilt_night.pins import place_pins
from retrospeedlab.games.quilt_night.quilt import Quilt
from retrospeedlab.games.quilt_night.snips import clear_snips, place_snip
from retrospeedlab.games.quilt_night.stage import at_finale, current_quilt, in_endless, quilt_index
from retrospeedlab.games.quilt_night.stitch import stitch_points
from retrospeedlab.games.quilt_night.tuning import (
    CLEAR_FRAMES,
    COLUMNS,
    COUNT_LIMIT,
    DUST_EVERY,
    FINALE_FRAMES,
    FIRST_LIVES,
    INTRO_FRAMES,
    LOST_FRAMES,
    MOST_LIVES,
    SAFE_FRAMES,
    SHAKE_FRAMES,
    START_POINT,
)
from retrospeedlab.games.shared.ram import set_triple, set_word, triple, word


def switch(ram: bytearray, mode: int, frames: int) -> None:
    ram[MODE], ram[MODE_TIMER] = mode, frames


def cue(ram: bytearray, mode: int, frames: int) -> None:
    switch(ram, mode, frames)
    signal(ram, MUSIC)


def pane_bits(quilt: Quilt) -> int:
    bits = 0
    for pane in quilt.panes:
        for row in range(pane.row, pane.row + pane.height):
            for column in range(pane.column, pane.column + pane.width):
                bits |= 1 << row * COLUMNS + column
    return bits


def lay_out(ram: bytearray) -> None:
    quilt = current_quilt(ram)
    bits = pane_bits(quilt)
    store_bits(ram, bits)
    ram[FRESH : FRESH + CLOTH_BYTES] = bytes(CLOTH_BYTES)
    set_word(ram, SEWN, bits.bit_count())
    place_needle(ram, START_POINT)
    ram[FLIERS : FLIERS + FLIER_SLOTS * FLIER_SIZE] = bytes(FLIER_SLOTS * FLIER_SIZE)
    ram[SNARL_NEXT] = 0
    for slot, flier in enumerate(quilt.fliers):
        place_flier(ram, slot, flier)
    clear_snips(ram)
    for slot, snip in enumerate(quilt.snips):
        place_snip(ram, slot, snip)
    place_pins(ram, quilt.pins)
    set_word(ram, DUST_TIMER, DUST_EVERY)
    ram[SAFE_TIMER] = 0


def begin_quilt(ram: bytearray) -> None:
    set_triple(ram, SPLIT_START, triple(ram, TIMER))
    lay_out(ram)
    cue(ram, INTRO, INTRO_FRAMES)


def restart_quilt(ram: bytearray) -> None:
    ram[LIVES] = FIRST_LIVES
    lay_out(ram)
    cue(ram, INTRO, INTRO_FRAMES)


def mishap(ram: bytearray, cause: int) -> None:
    burst(ram, needle_spot(ram), FLUFF, 12, 3)
    if ram[STITCHING]:
        place_needle(ram, stitch_points(ram)[0])
    ram[DEATH], ram[LIVES] = cause, max(0, ram[LIVES] - 1)
    set_word(ram, MISHAPS, min(COUNT_LIMIT, word(ram, MISHAPS) + 1))
    shake(ram, SHAKE_FRAMES)
    signal(ram, HURT)
    switch(ram, LOST, LOST_FRAMES)


def respawn(ram: bytearray) -> None:
    ram[SAFE_TIMER] = SAFE_FRAMES
    switch(ram, PLAY, 0)


def record_split(ram: bytearray) -> None:
    if in_endless(ram):
        return
    split = triple(ram, TIMER) - triple(ram, SPLIT_START)
    set_triple(ram, QUILT_SPLITS + quilt_index(ram) * SPLIT_SIZE, split)


def finish_quilt(ram: bytearray) -> None:
    record_split(ram)
    spot = needle_spot(ram)
    burst(ram, spot, CONFETTI, 20, 3)
    burst(ram, spot, STAR, 8, 2)
    if at_finale(ram):
        signal(ram, FANFARE)
        switch(ram, FINALE, FINALE_FRAMES)
        return
    signal(ram, DONE)
    switch(ram, CLEAR, CLEAR_FRAMES)


def next_quilt(ram: bytearray) -> None:
    if in_endless(ram):
        set_word(ram, CLEARED, min(COUNT_LIMIT, word(ram, CLEARED) + 1))
    else:
        ram[LEVEL] += 1
    ram[LIVES] = min(MOST_LIVES, ram[LIVES] + 1)
    begin_quilt(ram)
