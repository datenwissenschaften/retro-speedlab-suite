from dataclasses import dataclass

from retrospeedlab.games.counterfall.palette import (
    BONE,
    CYAN,
    FOG,
    GOLD,
    GREEN,
    INK,
    LIME,
    NIGHT,
    ORANGE,
    PINK,
    RED,
    RUST,
    SLATE,
    STEEL,
    TEAL,
    VIOLET,
)


@dataclass(slots=True, frozen=True)
class Theme:
    wall: tuple[tuple[int, int], ...]
    edge: int
    sky: int
    haze: int
    glow: int


THEMES = (
    Theme(((STEEL, TEAL), (SLATE, SLATE), (NIGHT, NIGHT)), CYAN, INK, NIGHT, TEAL),
    Theme(((STEEL, ORANGE), (SLATE, RUST), (NIGHT, NIGHT)), GOLD, INK, NIGHT, ORANGE),
    Theme(((STEEL, LIME), (SLATE, GREEN), (NIGHT, NIGHT)), LIME, INK, NIGHT, GREEN),
    Theme(((STEEL, PINK), (SLATE, VIOLET), (NIGHT, NIGHT)), PINK, INK, NIGHT, VIOLET),
    Theme(((STEEL, FOG), (SLATE, STEEL), (NIGHT, SLATE)), BONE, INK, NIGHT, CYAN),
    Theme(((STEEL, GOLD), (SLATE, RED), (NIGHT, NIGHT)), BONE, INK, NIGHT, RED),
)
