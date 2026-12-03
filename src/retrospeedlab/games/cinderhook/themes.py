from dataclasses import dataclass

from retrospeedlab.games.cinderhook.palette import (
    BARK,
    BONE,
    CYAN,
    DUSK,
    FOG,
    GOLD,
    GREEN,
    INK,
    NIGHT,
    ORANGE,
    PINK,
    PLUM,
    RED,
    SLATE,
    TEAL,
    WOOD,
)

Recolor = tuple[tuple[int, int], ...]


@dataclass(slots=True, frozen=True)
class Theme:
    sky: tuple[int, ...]
    far: int
    near: int
    lights: int
    roof: Recolor
    edge: int
    glow: int
    moon: int
    rain: bool


THEMES = (
    Theme((NIGHT, DUSK, PLUM, RED, ORANGE), DUSK, NIGHT, ORANGE, (), ORANGE, GOLD, GOLD, False),
    Theme(
        (INK, NIGHT, NIGHT, PLUM, PLUM),
        DUSK,
        NIGHT,
        GOLD,
        ((RED, TEAL), (ORANGE, CYAN), (PLUM, SLATE), (GOLD, BONE)),
        PINK,
        GOLD,
        BONE,
        False,
    ),
    Theme(
        (INK, INK, NIGHT, TEAL, TEAL),
        DUSK,
        INK,
        CYAN,
        ((RED, SLATE), (ORANGE, FOG), (PLUM, DUSK), (GOLD, BONE), (DUSK, NIGHT), (SLATE, TEAL)),
        CYAN,
        TEAL,
        FOG,
        False,
    ),
    Theme(
        (NIGHT, NIGHT, BARK, RED, ORANGE),
        PLUM,
        NIGHT,
        GOLD,
        ((RED, BARK), (ORANGE, WOOD), (PLUM, NIGHT), (DUSK, BARK), (SLATE, WOOD)),
        GOLD,
        ORANGE,
        BONE,
        False,
    ),
    Theme(
        (INK, INK, NIGHT, SLATE, SLATE),
        DUSK,
        INK,
        GOLD,
        ((RED, GREEN), (ORANGE, CYAN), (PLUM, TEAL), (GOLD, BONE), (DUSK, NIGHT)),
        GREEN,
        CYAN,
        FOG,
        True,
    ),
    Theme(
        (INK, INK, NIGHT, PLUM, PLUM),
        DUSK,
        INK,
        PINK,
        ((RED, PLUM), (ORANGE, PINK), (PLUM, DUSK), (DUSK, NIGHT)),
        PINK,
        RED,
        BONE,
        True,
    ),
)
