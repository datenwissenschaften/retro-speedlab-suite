from retrospeedlab.games.saltskid.circuit import endless_course
from retrospeedlab.games.saltskid.course import Course
from retrospeedlab.games.saltskid.courses import COURSES
from retrospeedlab.games.saltskid.geometry import Track, track_of
from retrospeedlab.games.saltskid.layout import ENDLESS, ENDLESS_CLEARED, ENDLESS_SEED, LEVEL
from retrospeedlab.games.saltskid.terrain import Field, field_of
from retrospeedlab.games.shared.ram import Memory, word


def course_of(ram: Memory) -> Course:
    if ram[ENDLESS]:
        return endless_course(word(ram, ENDLESS_SEED), word(ram, ENDLESS_CLEARED))
    return COURSES[ram[LEVEL]]


def track_now(ram: Memory) -> Track:
    return track_of(course_of(ram))


def field_now(ram: Memory) -> Field:
    return field_of(course_of(ram))


def race_number(ram: Memory) -> int:
    return word(ram, ENDLESS_CLEARED) if ram[ENDLESS] else ram[LEVEL]
