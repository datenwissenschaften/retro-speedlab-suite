from dataclasses import dataclass

Waypoint = tuple[int, int]


@dataclass(slots=True, frozen=True)
class Chamber:
    rows: tuple[str, ...]
    borer_path: tuple[Waypoint, ...]


@dataclass(slots=True, frozen=True)
class Mine:
    name: str
    chambers: tuple[Chamber, ...]
