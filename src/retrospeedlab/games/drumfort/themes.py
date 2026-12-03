from dataclasses import dataclass

from retrospeedlab.games.drumfort.palette import (
    BLUE,
    BRONZE,
    CREAM,
    GOLD,
    IRON,
    LEAF,
    MAROON,
    MOSS,
    NIGHT,
    ORANGE,
    PLUM,
    RUST,
    SKY,
    STEEL,
)


@dataclass(slots=True, frozen=True)
class Theme:
    sky: tuple[int, int]
    ridge: tuple[int, int]
    ground: tuple[int, int]
    speck: int
    sun: int
    skyline: int
    weather: int


HILLS, ORCHARD, CHIMNEYS, TOWERS, ROOFS, PIPES = range(6)
CLEAR_SKY, LEAVES, SMOKE, STARS, RAIN, EMBERS = range(6)

THEMES = (
    Theme((SKY, CREAM), (LEAF, MOSS), (LEAF, MOSS), GOLD, GOLD, HILLS, CLEAR_SKY),
    Theme((ORANGE, GOLD), (MOSS, BRONZE), (MOSS, BRONZE), ORANGE, CREAM, ORCHARD, LEAVES),
    Theme((PLUM, MAROON), (IRON, NIGHT), (IRON, STEEL), NIGHT, ORANGE, CHIMNEYS, SMOKE),
    Theme((NIGHT, PLUM), (BLUE, NIGHT), (BLUE, PLUM), SKY, CREAM, TOWERS, STARS),
    Theme((IRON, NIGHT), (NIGHT, IRON), (IRON, BLUE), SKY, STEEL, ROOFS, RAIN),
    Theme((MAROON, NIGHT), (RUST, MAROON), (PLUM, NIGHT), ORANGE, RUST, PIPES, EMBERS),
)
TITLE_THEME = THEMES[3]
