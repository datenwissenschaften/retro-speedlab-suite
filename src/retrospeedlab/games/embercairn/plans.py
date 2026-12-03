from dataclasses import dataclass

Point = tuple[int, int]
ROCK, TUFT, MENHIR = range(3)


@dataclass(slots=True, frozen=True)
class Waves:
    every: int
    batch: int
    weights: tuple[int, int, int]
    haste: int
    cap: int


@dataclass(slots=True, frozen=True)
class Boss:
    name: str
    health: int
    speed: int
    charge_every: int
    summon_every: int
    summons: int
    tide: bool


@dataclass(slots=True, frozen=True)
class Scenery:
    kind: int
    x: int
    y: int


@dataclass(slots=True, frozen=True)
class NightPlan:
    name: str
    hint: str
    theme: int
    hearth: Point
    dens: tuple[Point, ...]
    quota: int
    waves: Waves
    boss: Boss | None
    scenery: tuple[Scenery, ...]
