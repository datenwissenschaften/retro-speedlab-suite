from dataclasses import dataclass

from retrospeedlab.games.embercairn.palette import (
    BLOOD,
    CLAY,
    DUSK,
    EMBER,
    FERN,
    FLAME,
    FROST,
    HEATH,
    INK,
    MIST,
    MOSS,
    PEAT,
    PLUM,
    SLATE,
)

Recolor = tuple[tuple[int, int], ...]


@dataclass(slots=True, frozen=True)
class Theme:
    ground: Recolor
    accent: int
    shade: int


def ground(base: int, speck: int, dark: int) -> Recolor:
    return ((MOSS, base), (FERN, speck), (DUSK, dark))


THEMES = (
    Theme(ground(MOSS, FERN, DUSK), EMBER, MOSS),
    Theme(ground(HEATH, PLUM, DUSK), PLUM, HEATH),
    Theme(ground(DUSK, MOSS, INK), FROST, MOSS),
    Theme(ground(SLATE, MIST, DUSK), MIST, SLATE),
    Theme(ground(PEAT, CLAY, DUSK), FROST, PEAT),
    Theme(ground(MOSS, HEATH, INK), FLAME, HEATH),
    Theme(ground(DUSK, SLATE, INK), BLOOD, SLATE),
)
