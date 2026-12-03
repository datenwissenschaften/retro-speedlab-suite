from dataclasses import dataclass


@dataclass(slots=True, frozen=True)
class FloorPlan:
    rows: tuple[str, ...]
    foes: dict[str, tuple[int, int]]


@dataclass(slots=True, frozen=True)
class TowerPlan:
    name: str
    tagline: str
    theme: int
    start_power: int
    growth: tuple[int, int]
    floors: tuple[FloorPlan, ...]
