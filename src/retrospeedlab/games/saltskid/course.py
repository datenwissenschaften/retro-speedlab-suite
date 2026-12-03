from dataclasses import dataclass

Point = tuple[int, int]


@dataclass(slots=True, frozen=True)
class Band:
    kind: int
    start: int
    end: int
    left: int
    right: int


@dataclass(slots=True, frozen=True)
class Rock:
    at: int
    side: int
    radius: int


@dataclass(slots=True, frozen=True)
class Rival:
    name: str
    look: int
    pace: int
    lane: int
    surge: bool


@dataclass(slots=True, frozen=True, eq=False)
class Course:
    name: str
    tagline: str
    width: int
    height: int
    points: tuple[Point, ...]
    half_width: int
    laps: int
    wind: int
    theme: int
    song: int
    rivals: tuple[Rival, ...]
    bands: tuple[Band, ...]
    rocks: tuple[Rock, ...]
