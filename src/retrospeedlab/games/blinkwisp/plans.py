from dataclasses import dataclass


@dataclass(slots=True, frozen=True)
class RoomPlan:
    rows: tuple[str, ...]
    exits: tuple[tuple[int, int, int], ...]


@dataclass(slots=True, frozen=True)
class AreaPlan:
    name: str
    hint: str
    rooms: tuple[RoomPlan, ...]
