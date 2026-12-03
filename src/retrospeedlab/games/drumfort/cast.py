from dataclasses import dataclass

from retrospeedlab.games.drumfort.codes import (
    BRUTE,
    BULWARK,
    CORKER,
    FERROX,
    FUSE,
    HELMBUG,
    NIBBLER,
    SCUTTLER,
    SKIPPER,
    SPARKER,
    WINDER,
)


@dataclass(slots=True, frozen=True)
class Defender:
    name: str
    cost: int
    hp: int
    reload: int
    first: int
    firepower: int


@dataclass(slots=True, frozen=True)
class Foe:
    name: str
    hp: int
    speed: int
    bite: int
    chew_every: int
    shield: int
    scrap: int
    half_width: int


DEFENDERS = {
    WINDER: Defender("Winder", 50, 8, 200, 90, 0),
    CORKER: Defender("Corker", 75, 10, 42, 12, 1),
    BULWARK: Defender("Bulwark", 50, 64, 0, 0, 0),
    SPARKER: Defender("Sparker", 125, 10, 72, 20, 2),
    FUSE: Defender("Fuse", 75, 8, 0, 0, 2),
}
FOES = {
    NIBBLER: Foe("Nibbler", 6, 5, 1, 12, 0, 10, 6),
    SCUTTLER: Foe("Scuttler", 4, 9, 1, 10, 0, 10, 6),
    HELMBUG: Foe("Helmbug", 6, 5, 1, 12, 4, 15, 7),
    SKIPPER: Foe("Skipper", 7, 6, 1, 12, 0, 15, 6),
    BRUTE: Foe("Brute", 20, 3, 3, 16, 0, 30, 9),
    FERROX: Foe("Ferrox", 130, 2, 30, 30, 0, 0, 14),
}
