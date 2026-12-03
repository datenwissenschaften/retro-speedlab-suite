from dataclasses import dataclass

from retrospeedlab.games.hushbeat.palette import (
    CYAN,
    DUSK,
    FOG,
    GOLD,
    GREEN,
    INK,
    LIME,
    NIGHT,
    ORANGE,
    PINK,
    PLUM,
    RED,
    SLATE,
    TEAL,
    WOOD,
)


@dataclass(slots=True, frozen=True)
class Theme:
    floor: tuple[int, int]
    planks: bool
    rug: tuple[int, int]
    wall_top: int
    wall_face: tuple[int, int]
    trim: int
    pillar: str
    shade: str
    accent: int


THEMES = (
    Theme((WOOD, NIGHT), True, (PLUM, GOLD), INK, (GREEN, TEAL), GOLD, "Shelf", "Curtain", ORANGE),
    Theme((DUSK, NIGHT), False, (RED, GOLD), INK, (PLUM, DUSK), GOLD, "Statue", "Curtain", PINK),
    Theme((TEAL, DUSK), False, (DUSK, CYAN), INK, (SLATE, DUSK), FOG, "Lockers", "Curtain", CYAN),
    Theme((PLUM, NIGHT), True, (RED, ORANGE), INK, (RED, PLUM), GOLD, "Crate", "Rack", RED),
    Theme((GREEN, NIGHT), False, (TEAL, LIME), INK, (GREEN, TEAL), LIME, "Books", "Plant", LIME),
    Theme((SLATE, NIGHT), False, (PLUM, PINK), INK, (DUSK, PLUM), PINK, "Pipes", "Curtain", GOLD),
)
