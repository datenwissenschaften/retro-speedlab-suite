from dataclasses import dataclass

from retrospeedlab.games.keytooth.palette import (
    BRASS,
    CYAN,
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
    RUST,
    STONE,
    TEAL,
)

Recolor = tuple[tuple[int, int], ...]


@dataclass(slots=True, frozen=True)
class Theme:
    wall: Recolor
    floor: Recolor
    block: str
    accent: int


def wall(main: int, mortar: int, light: int) -> Recolor:
    return ((STONE, main), (DUSK, mortar), (MIST, light))


def ground(base: int, line: int) -> Recolor:
    return ((NIGHT, base), (DUSK, line))


THEMES = (
    Theme(wall(STONE, DUSK, MIST), ground(NIGHT, DUSK), "Crate", GOLD),
    Theme(wall(RUST, INK, ORANGE), ground(NIGHT, DUSK), "Crate", ORANGE),
    Theme(wall(PLUM, INK, ROSE), ground(NIGHT, PLUM), "Candles", ROSE),
    Theme(wall(TEAL, DUSK, CYAN), ground(INK, DUSK), "Bell", CYAN),
    Theme(wall(MOSS, INK, GOLD), ground(NIGHT, DUSK), "Safe", MOSS),
    Theme(wall(PLUM, INK, BRASS), ground(INK, PLUM), "Safe", RED),
)
