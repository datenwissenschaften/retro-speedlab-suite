from dataclasses import dataclass

from retrospeedlab.games.zenith_rush.palette import (
    BLUE,
    CYAN,
    DUSK,
    NAVY,
    ORCHID,
    PEACH,
    SILVER,
    STEEL,
    VIOLET,
    VOID,
    WHITE,
)


@dataclass(slots=True, frozen=True)
class Theme:
    sky: tuple[int, int]
    specks: tuple[int, int]
    far_piece: str
    near_piece: str
    rain: bool
    nebula: bool


NO_PIECE = ""

THEMES = (
    Theme((DUSK, PEACH), (WHITE, VIOLET), "Cloud", "Islet", False, False),
    Theme((NAVY, DUSK), (PEACH, VIOLET), "Cloud", "Girder", False, False),
    Theme((NAVY, BLUE), (CYAN, SILVER), "Cloud", "Cloud", False, False),
    Theme((VOID, NAVY), (STEEL, DUSK), "Thundercloud", NO_PIECE, True, False),
    Theme((VOID, VOID), (WHITE, SILVER), "Module", "Girder", False, False),
    Theme((VOID, VOID), (WHITE, ORCHID), NO_PIECE, NO_PIECE, False, True),
)
TITLE_THEME = Theme((VOID, NAVY), (WHITE, VIOLET), NO_PIECE, NO_PIECE, False, True)
NEBULA_COLOURS = (DUSK, VIOLET, NAVY)
