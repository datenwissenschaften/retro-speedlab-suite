from retrospeedlab.games.shared.pad import A, B
from retrospeedlab.games.shared.ram import set_word, word
from retrospeedlab.games.windrung.balloon import balloon_point, drift
from retrospeedlab.games.windrung.codes import BURNER, JET_BANNER, JETSTREAM, LOST, POP, SHARD, THUNDER, VENT
from retrospeedlab.games.windrung.courses import Course
from retrospeedlab.games.windrung.effects import banner, burst, shake, signal
from retrospeedlab.games.windrung.field import bolt_phase, camera_x, layer_of
from retrospeedlab.games.windrung.gusts import tick_gust
from retrospeedlab.games.windrung.hazards import bolt_columns, delivered, popped
from retrospeedlab.games.windrung.layout import COURSE_CLOCK, IN_JET, JET_FRAMES, LIVES, POPS
from retrospeedlab.games.windrung.stage import current_course
from retrospeedlab.games.windrung.transitions import mail_delivered, switch
from retrospeedlab.games.windrung.tuning import (
    BOLT_PERIOD,
    BOLT_STRIKE,
    BYTE_LIMIT,
    CLOCK_WRAP,
    COUNT_LIMIT,
    JET,
    LOST_FRAMES,
    SHAKE_FRAMES,
    TILE,
    VIEW_COLUMNS,
)

ENGINE_BEAT = 8
THUNDER_SHAKE = 4


def pop(ram: bytearray) -> None:
    ram[LIVES] = max(0, ram[LIVES] - 1)
    ram[POPS] = min(BYTE_LIMIT, ram[POPS] + 1)
    burst(ram, balloon_point(ram), SHARD, 16, 3)
    shake(ram, SHAKE_FRAMES)
    signal(ram, POP)
    switch(ram, LOST, LOST_FRAMES)


def ride_jet(ram: bytearray, course: Course, y: int) -> None:
    if abs(course.winds[layer_of(y)]) < JET:
        ram[IN_JET] = 0
        return
    set_word(ram, JET_FRAMES, min(COUNT_LIMIT, word(ram, JET_FRAMES) + 1))
    if not ram[IN_JET]:
        ram[IN_JET] = 1
        banner(ram, JET_BANNER, 0)
        signal(ram, JETSTREAM)


def rumble(ram: bytearray, course: Course, clock: int, x: int) -> None:
    left = camera_x(course, x) // TILE
    for column in bolt_columns(course):
        if left <= column <= left + VIEW_COLUMNS and bolt_phase(course, column, clock) == BOLT_PERIOD - BOLT_STRIKE:
            signal(ram, THUNDER)
            shake(ram, THUNDER_SHAKE)
            return


def engine_sounds(ram: bytearray, held: int, clock: int) -> None:
    if clock % ENGINE_BEAT:
        return
    if held & A:
        signal(ram, BURNER)
    elif held & B:
        signal(ram, VENT)


def update_play(ram: bytearray, held: int, pressed: int) -> None:
    clock = (word(ram, COURSE_CLOCK) + 1) % CLOCK_WRAP
    set_word(ram, COURSE_CLOCK, clock)
    course = current_course(ram)
    tick_gust(ram, course)
    drift(ram, course, held)
    point = balloon_point(ram)
    if delivered(course, point):
        mail_delivered(ram)
        return
    if popped(course, point, clock):
        pop(ram)
        return
    ride_jet(ram, course, point[1])
    rumble(ram, course, clock, point[0])
    engine_sounds(ram, held, clock)
