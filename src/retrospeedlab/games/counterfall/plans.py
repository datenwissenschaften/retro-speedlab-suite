from dataclasses import dataclass


@dataclass(slots=True, frozen=True)
class Saw:
    column: int
    row: int
    columns: int
    rows: int
    period: int
    phase: int


@dataclass(slots=True, frozen=True)
class RoomPlan:
    name: str
    rows: tuple[str, ...]
    exits: tuple[tuple[int, int], ...]
    saws: tuple[Saw, ...]


@dataclass(slots=True, frozen=True)
class AreaPlan:
    name: str
    hint: str
    rooms: tuple[RoomPlan, ...]
