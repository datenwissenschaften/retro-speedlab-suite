from dataclasses import dataclass

from retrospeedlab.games.blinkwisp.palette import (
    BONE,
    BROWN,
    CYAN,
    DEEP,
    DUSK,
    GOLD,
    INK,
    MIST,
    MOSS,
    NIGHT,
    ORANGE,
    PLUM,
    RED,
    ROSE,
    STONE,
    TEAL,
)


@dataclass(slots=True, frozen=True)
class Theme:
    stone: tuple[tuple[int, int], ...]
    floor: tuple[tuple[int, int], ...]


THEMES = (
    Theme(((DUSK, BROWN), (STONE, ORANGE), (MIST, GOLD)), ((NIGHT, DUSK), (DUSK, NIGHT))),
    Theme(((DUSK, MIST), (STONE, BONE), (MIST, BONE)), ((DUSK, DEEP),)),
    Theme(((DUSK, DEEP), (STONE, MOSS), (MIST, GOLD)), ((NIGHT, BROWN), (DUSK, INK))),
    Theme(((DUSK, BROWN), (STONE, RED), (MIST, ORANGE)), ((NIGHT, STONE), (DUSK, DUSK))),
    Theme(((DUSK, TEAL), (STONE, CYAN), (MIST, BONE)), ((DUSK, INK),)),
    Theme(((DUSK, PLUM), (STONE, ROSE), (MIST, BONE)), ()),
)
