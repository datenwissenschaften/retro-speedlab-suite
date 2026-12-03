from collections.abc import Callable
from dataclasses import dataclass

from retrospeedlab.games.shared.pad import buttons_of
from retrospeedlab.games.shared.ram import Memory, signed_byte, word
from retrospeedlab.games.windrung import cartridge
from retrospeedlab.games.windrung.balloon import balloon_point
from retrospeedlab.games.windrung.codes import COLLAPSE, LOST, OVER
from retrospeedlab.games.windrung.drift import distance_at
from retrospeedlab.games.windrung.hazards import charged
from retrospeedlab.games.windrung.layout import COURSE_CLOCK, MODE, VELOCITY_X, VELOCITY_Y
from retrospeedlab.games.windrung.stage import current_course

HOLD = 6
BEAM = 160
STEP_LIMIT = 900
POSITION_CELL = 3
SPEED_CELL = 6
DANGER = 400
FAILED = frozenset({LOST, COLLAPSE, OVER})
CHORDS = tuple(
    "+".join(part for part in (lift, side) if part) for lift in ("", "A", "B") for side in ("", "LEFT", "RIGHT")
)
BUTTONS = {chord: buttons_of(chord) for chord in CHORDS}


@dataclass(slots=True)
class Flight:
    ram: bytearray
    presses: list[str]


def cell(ram: Memory) -> tuple[int, int, int, int]:
    x, y = balloon_point(ram)
    return (
        x // POSITION_CELL,
        y // POSITION_CELL,
        signed_byte(ram, VELOCITY_X) // SPEED_CELL,
        signed_byte(ram, VELOCITY_Y) // SPEED_CELL,
    )


def flown(flight: Flight, chord: str, done: Callable[[Memory], bool]) -> Flight | None:
    ram, presses = bytearray(flight.ram), list(flight.presses)
    for _ in range(HOLD):
        cartridge.step(ram, BUTTONS[chord])
        presses.append(chord)
        if ram[MODE] in FAILED:
            return None
        if done(ram):
            return Flight(ram, presses)
    return Flight(ram, presses)


def fly_course(start: bytearray, done: Callable[[Memory], bool]) -> list[str] | None:
    course = current_course(start)
    beam = [Flight(bytearray(start), [])]
    for _ in range(STEP_LIMIT):
        found: dict[tuple[int, int, int, int], tuple[int, Flight]] = {}
        finished: list[Flight] = []
        for flight in beam:
            for chord in CHORDS:
                child = flown(flight, chord, done)
                if child is None:
                    continue
                if done(child.ram):
                    finished.append(child)
                    continue
                point = balloon_point(child.ram)
                velocity = signed_byte(child.ram, VELOCITY_X)
                danger = charged(course, point, velocity, word(child.ram, COURSE_CLOCK))
                score = distance_at(course, point) + DANGER * danger
                key = cell(child.ram)
                if key not in found or score < found[key][0]:
                    found[key] = (score, child)
        if finished:
            best = min(finished, key=lambda flight: len(flight.presses))
            start[:] = best.ram
            return best.presses
        if not found:
            return None
        beam = [flight for _, flight in sorted(found.values(), key=lambda pair: pair[0])[:BEAM]]
    return None
