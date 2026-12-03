from dataclasses import dataclass


@dataclass(slots=True, frozen=True)
class Guard:
    anchor: str
    facing: str
    route: str
    sight: int


@dataclass(slots=True, frozen=True)
class Lamp:
    anchor: str
    route: str
    reach: int


@dataclass(slots=True, frozen=True)
class Laser:
    anchor: str
    direction: str
    length: int
    pattern: str


@dataclass(slots=True, frozen=True)
class Camera:
    anchor: str
    turns: str
    sight: int


@dataclass(slots=True, frozen=True)
class Cast:
    guards: tuple[Guard, ...]
    lamps: tuple[Lamp, ...]
    lasers: tuple[Laser, ...]
    cameras: tuple[Camera, ...]


@dataclass(slots=True, frozen=True)
class RoomPlan:
    name: str
    rows: tuple[str, ...]
    casts: tuple[Cast, ...]
    caged: bool


@dataclass(slots=True, frozen=True)
class HeistPlan:
    name: str
    hint: str
    prize: str
    base_tempo: int
    rooms: tuple[RoomPlan, ...]
