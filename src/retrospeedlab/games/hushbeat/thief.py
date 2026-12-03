from retrospeedlab.games.hushbeat.clock import tick
from retrospeedlab.games.hushbeat.codes import (
    EAST,
    GOOD,
    NO_MOVE,
    NORTH,
    PERFECT,
    PLAY,
    SOUTH,
    STUMBLED,
    TRIP,
    TRIP_POP,
    WEST,
)
from retrospeedlab.games.hushbeat.effects import pop, signal
from retrospeedlab.games.hushbeat.layout import (
    ACTED,
    BEAT_LENGTH,
    BEAT_PHASE,
    BEST_STREAK,
    DASH_WAIT,
    GRADE,
    GRADE_TIMER,
    HERO_CELL,
    MODE,
    QUEUED,
    ROOM_BEAT,
    STREAK,
    TRIPPED,
    VERDICT_DUE,
)
from retrospeedlab.games.hushbeat.rules import move_code
from retrospeedlab.games.hushbeat.tuning import COUNT_LIMIT, EARLY_WINDOW, GRADE_FRAMES, LATE_WINDOW, PERFECT_WINDOW
from retrospeedlab.games.hushbeat.verdict import commit
from retrospeedlab.games.shared.pad import DOWN, LEFT, RIGHT, UP, A
from retrospeedlab.games.shared.ram import Memory, set_word, word

PAD = ((RIGHT, EAST), (LEFT, WEST), (UP, NORTH), (DOWN, SOUTH))


def read_move(held: int, pressed: int) -> int:
    for bit, direction in PAD:
        if pressed & bit:
            return move_code(direction, bool(held & A))
    if pressed & A:
        for bit, direction in PAD:
            if held & bit:
                return move_code(direction, True)
    return NO_MOVE


def in_late(ram: Memory) -> bool:
    return ram[BEAT_PHASE] <= LATE_WINDOW


def in_early(ram: Memory) -> bool:
    return ram[BEAT_LENGTH] - ram[BEAT_PHASE] <= EARLY_WINDOW


def grade(ram: bytearray, offset: int) -> None:
    perfect = offset <= PERFECT_WINDOW
    ram[GRADE], ram[GRADE_TIMER] = (PERFECT if perfect else GOOD), GRADE_FRAMES
    streak = min(COUNT_LIMIT, word(ram, STREAK) + 1)
    set_word(ram, STREAK, streak)
    set_word(ram, BEST_STREAK, max(streak, word(ram, BEST_STREAK)))


def trip(ram: bytearray) -> None:
    if ram[TRIPPED]:
        return
    ram[TRIPPED], ram[QUEUED] = 1, 0
    ram[GRADE], ram[GRADE_TIMER] = STUMBLED, GRADE_FRAMES
    set_word(ram, STREAK, 0)
    pop(ram, TRIP_POP, ram[HERO_CELL])
    signal(ram, TRIP)


def act(ram: bytearray, move: int) -> None:
    ram[ACTED], ram[VERDICT_DUE] = 1, 0
    commit(ram, move)


def on_beat(ram: bytearray) -> None:
    set_word(ram, ROOM_BEAT, min(COUNT_LIMIT, word(ram, ROOM_BEAT) + 1))
    ram[DASH_WAIT] = max(0, ram[DASH_WAIT] - 1)
    ram[VERDICT_DUE], ram[ACTED], ram[TRIPPED] = 1, ram[TRIPPED], 0
    if ram[QUEUED]:
        move, ram[QUEUED] = ram[QUEUED], 0
        act(ram, move)


def press(ram: bytearray, move: int) -> None:
    if in_late(ram):
        if not ram[ACTED]:
            grade(ram, ram[BEAT_PHASE])
            act(ram, move)
        return
    if in_early(ram):
        if not ram[QUEUED] and not ram[TRIPPED]:
            ram[QUEUED] = move
            grade(ram, ram[BEAT_LENGTH] - ram[BEAT_PHASE])
        return
    trip(ram)


def update_thief(ram: bytearray, held: int, pressed: int) -> None:
    if tick(ram):
        on_beat(ram)
    move = read_move(held, pressed)
    if move and ram[MODE] == PLAY:
        press(ram, move)
    if ram[MODE] == PLAY and ram[VERDICT_DUE] and ram[BEAT_PHASE] >= LATE_WINDOW:
        act(ram, NO_MOVE)
