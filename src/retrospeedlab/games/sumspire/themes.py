from dataclasses import dataclass

from retrospeedlab.games.sumspire.palette import (
    BLUE,
    BROWN,
    DUSK,
    GOLD,
    INK,
    LIME,
    MIST,
    NIGHT,
    ORANGE,
    PLUM,
    RED,
    STONE,
    TEAL,
    WHITE,
)

TILE_LIGHT, TILE_MID, TILE_DARK = MIST, STONE, DUSK
BACK_MID, BACK_DARK = STONE, NIGHT


@dataclass(slots=True, frozen=True)
class Theme:
    light: int
    mid: int
    dark: int
    back_mid: int
    back_dark: int
    sky: int
    glow: int

    def tile_swaps(self) -> tuple[tuple[int, int], ...]:
        return (TILE_LIGHT, self.light), (TILE_MID, self.mid), (TILE_DARK, self.dark)

    def backdrop_swaps(self) -> tuple[tuple[int, int], ...]:
        return (BACK_MID, self.back_mid), (BACK_DARK, self.back_dark)


THEMES = (
    Theme(LIME, STONE, DUSK, NIGHT, INK, BLUE, LIME),
    Theme(GOLD, BROWN, NIGHT, BROWN, INK, DUSK, GOLD),
    Theme(WHITE, MIST, STONE, DUSK, NIGHT, BLUE, WHITE),
    Theme(GOLD, STONE, NIGHT, DUSK, INK, TEAL, GOLD),
    Theme(ORANGE, RED, PLUM, NIGHT, INK, RED, ORANGE),
    Theme(GOLD, PLUM, NIGHT, DUSK, INK, PLUM, GOLD),
)
