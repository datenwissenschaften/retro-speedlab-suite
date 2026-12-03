from collections.abc import Iterator
from dataclasses import dataclass
from itertools import count

from retrospeedlab.games.milkhop.lanes import MIDDLE_LANES, District, Lane, canal, district, path, road
from retrospeedlab.games.shared.endless import level_seed, mixed

CAPPED_FROM = 12
SEED_SPREAD = 0x9E37
PATTERN_CELLS = (18, 26)
SAFE_GAP = 3
SWANS_FROM = 3
DOOR_COLUMNS = (1, 14)


@dataclass(slots=True, frozen=True)
class Traffic:
    units: tuple[str, ...]
    gaps: tuple[int, int]
    speeds: tuple[int, int]


def ramp(number: int) -> int:
    return min(number, CAPPED_FROM)


def road_traffic(number: int) -> Traffic:
    level = ramp(number)
    units = ("CC", "b") if level < 3 else ("CC", "b", "TTT") if level < 7 else ("TTT", "b", "CC", "TTTTTT")
    return Traffic(units, (SAFE_GAP + 2 - level // 6, SAFE_GAP + 7 - level // 3), (8 + level, 14 + level * 3 // 2))


def canal_traffic(number: int) -> Traffic:
    level = ramp(number)
    units = ("BBBB",) if level < 2 else ("BBBB", "PP") if level < 8 else ("PP", "BBBB", "PP")
    return Traffic(units, (2, 3 + level // 6), (6 + level // 2, 10 + level // 2))


def swan_traffic(number: int) -> Traffic:
    return Traffic(("s",), (6, 12 - ramp(number) // 3), (3, 5 + ramp(number) // 4))


def draws(seed: int) -> Iterator[int]:
    return (mixed(seed * SEED_SPREAD + index) for index in count())


def between(rolls: Iterator[int], bounds: tuple[int, int]) -> int:
    return bounds[0] + next(rolls) % (bounds[1] - bounds[0] + 1)


def pattern(rolls: Iterator[int], traffic: Traffic) -> str:
    cells = between(rolls, PATTERN_CELLS)
    text = ""
    while len(text) < cells:
        text += traffic.units[next(rolls) % len(traffic.units)] + "." * between(rolls, traffic.gaps)
    return text


def moving(rolls: Iterator[int], traffic: Traffic) -> tuple[str, int]:
    speed = between(rolls, traffic.speeds)
    return pattern(rolls, traffic), speed if next(rolls) % 2 else -speed


def group(rolls: Iterator[int], number: int) -> list[Lane]:
    size = 1 + next(rolls) % min(3, 1 + ramp(number) // 4)
    if next(rolls) % 2:
        return [road(*moving(rolls, road_traffic(number))) for _ in range(size)]
    return [canal(*moving(rolls, canal_traffic(number))) for _ in range(size)]


def towpath(rolls: Iterator[int], number: int) -> Lane:
    if ramp(number) >= SWANS_FROM and next(rolls) % 2:
        return path(*moving(rolls, swan_traffic(number)))
    return path("." * PATTERN_CELLS[0], 0)


def endless_district(seed: int, number: int) -> District:
    rolls = draws(level_seed(seed, number))
    lanes: list[Lane] = []
    while len(lanes) < MIDDLE_LANES:
        lanes += group(rolls, number)
        lanes.append(towpath(rolls, number))
    door = between(rolls, DOOR_COLUMNS)
    return district(f"ENDLESS STREET {number + 1}", tuple(lanes[:MIDDLE_LANES]), (door,))
