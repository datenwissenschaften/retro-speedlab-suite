from dataclasses import dataclass

from retrospeedlab.games.scarabogey.palette import (
    BARK,
    CREAM,
    GOLD,
    GRASS,
    INK,
    LEAF,
    LIME,
    MOSS,
    NIGHT,
    RED,
    SAND,
    SKY,
    SOIL,
    STONE,
    TEAL,
)


@dataclass(slots=True, frozen=True)
class Theme:
    lawn: int
    stripe: int
    bed: int
    blooms: tuple[int, int]
    ground: int
    speck: int
    arrow: int
    song: int


THEMES = (
    Theme(GRASS, LEAF, SOIL, (CREAM, GOLD), MOSS, LEAF, LIME, 1),
    Theme(GRASS, LEAF, BARK, (RED, CREAM), MOSS, RED, LIME, 2),
    Theme(LEAF, GRASS, MOSS, (CREAM, SKY), NIGHT, TEAL, LIME, 3),
    Theme(LIME, GRASS, BARK, (LEAF, CREAM), SOIL, BARK, CREAM, 4),
    Theme(GRASS, LEAF, STONE, (CREAM, SAND), NIGHT, STONE, LIME, 5),
    Theme(LEAF, MOSS, NIGHT, (TEAL, SKY), INK, NIGHT, LIME, 6),
    Theme(BARK, SOIL, MOSS, (GOLD, RED), INK, SOIL, SAND, 7),
)
