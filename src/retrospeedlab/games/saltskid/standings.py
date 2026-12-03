from retrospeedlab.games.saltskid.codes import FINAL_LAP_BANNER, GUST, LAP, LAP_BANNER, OVERTAKE, OVERTAKE_POPUP
from retrospeedlab.games.saltskid.course import Course
from retrospeedlab.games.saltskid.effects import banner, popup, signal
from retrospeedlab.games.saltskid.geometry import Track
from retrospeedlab.games.saltskid.layout import (
    BEST_LAP,
    LAP_SIZE,
    LAP_START,
    LAP_TIMES,
    LAST_LAP,
    OVERTAKES,
    PLACE,
    PROGRESS,
    RNG,
    SPLIT,
    WIND_ANGLE,
    WIND_POWER,
    WIND_TIMER,
)
from retrospeedlab.games.saltskid.layout import LAP as LAPS_DONE
from retrospeedlab.games.saltskid.rivals import standings
from retrospeedlab.games.saltskid.tuning import WIND_FRAMES
from retrospeedlab.games.shared.lcg import next_random
from retrospeedlab.games.shared.ram import Memory, set_triple, set_word, signed_triple, triple, word


def finish_line(course: Course, track: Track) -> int:
    return course.laps * track.lap_units()


def crossed(ram: Memory, course: Course, track: Track) -> bool:
    return signed_triple(ram, PROGRESS) >= finish_line(course, track)


def outsailed(ram: Memory) -> bool:
    return any(done for _, done in standings(ram))


def standing(ram: Memory) -> int:
    progress = signed_triple(ram, PROGRESS)
    return sum(done or dist > progress for dist, done in standings(ram))


def count_lap(ram: bytearray, course: Course, track: Track) -> None:
    reached = signed_triple(ram, PROGRESS) // track.lap_units()
    if reached <= ram[LAPS_DONE] or reached > course.laps:
        return
    time = triple(ram, SPLIT) - triple(ram, LAP_START)
    set_triple(ram, LAP_START, triple(ram, SPLIT))
    set_triple(ram, LAP_TIMES + (reached - 1) % course.laps * LAP_SIZE, time)
    set_triple(ram, LAST_LAP, time)
    best = triple(ram, BEST_LAP)
    set_triple(ram, BEST_LAP, min(best, time) if best else time)
    ram[LAPS_DONE] = reached
    signal(ram, LAP)
    if reached < course.laps:
        banner(ram, FINAL_LAP_BANNER if reached == course.laps - 1 else LAP_BANNER)


def rank(ram: bytearray) -> None:
    place = standing(ram)
    if place < ram[PLACE]:
        signal(ram, OVERTAKE)
        popup(ram, OVERTAKE_POPUP, place)
        set_word(ram, OVERTAKES, min(0xFFFF, word(ram, OVERTAKES) + 1))
    ram[PLACE] = place


def gusts(ram: bytearray, course: Course) -> None:
    ram[WIND_TIMER] = max(0, ram[WIND_TIMER] - 1)
    if ram[WIND_TIMER] or not course.wind:
        return
    ram[WIND_TIMER] = WIND_FRAMES
    ram[WIND_ANGLE] = next_random(ram, RNG)
    ram[WIND_POWER] = 1 + next_random(ram, RNG) % course.wind
    signal(ram, GUST)
