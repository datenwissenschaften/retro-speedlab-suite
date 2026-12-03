from dataclasses import dataclass

from retrospeedlab.games.windrung.horizons import ANVILS, HILLS, PEAKS, ROOFS, SEA, VORTEX
from retrospeedlab.games.windrung.palette import (
    BRICK,
    DEEP,
    EARTH,
    GRASS,
    INK,
    LEAF,
    MIST,
    NIGHT,
    PALE,
    PEACH,
    SKY,
    SLATE,
    STEEL,
    STRAW,
    WHITE,
)


@dataclass(slots=True, frozen=True)
class Theme:
    stripes: tuple[int, int]
    fill: int
    shade: int
    surface: int
    thorn: str
    streak: int
    cloudy: bool
    detail: int
    horizon: int


SPECKLES, WINDOWS, STRATA, SNOW = range(4)

THEMES = (
    Theme((SKY, PALE), EARTH, LEAF, GRASS, "Thistle", WHITE, False, SPECKLES, HILLS),
    Theme((PEACH, PALE), STEEL, SLATE, BRICK, "Antenna", WHITE, False, WINDOWS, ROOFS),
    Theme((PALE, MIST), STRAW, EARTH, GRASS, "Spike", WHITE, False, STRATA, SEA),
    Theme((NIGHT, SLATE), STEEL, SLATE, MIST, "Spike", STEEL, True, SPECKLES, ANVILS),
    Theme((DEEP, SKY), STEEL, SLATE, WHITE, "Ice", WHITE, False, SNOW, PEAKS),
    Theme((NIGHT, DEEP), SLATE, INK, STEEL, "Spike", MIST, True, SPECKLES, VORTEX),
)


def theme_of(index: int) -> Theme:
    return THEMES[index % len(THEMES)]
