from dataclasses import dataclass
from itertools import accumulate

from retrospeedlab.games.hailward.art import (
    BOAT_ICON,
    CHIP,
    DINGHY,
    FLOE,
    GULL,
    HAILSTONE,
    KEEPER,
    KNOT,
    LAMP_ICON,
    PORTRAIT,
    SHARD,
    SMACK,
    TRAWLER,
    WINDOW_DARK,
    WINDOW_LIT,
    Rows,
)
from retrospeedlab.games.hailward.art_story import HERRING, MAUD, MAUD_POLISH, MAUD_WAVE, MEG, MEG_STEP
from retrospeedlab.games.hailward.palette import LEGEND
from retrospeedlab.games.shared.font import FontSheet, install_font
from retrospeedlab.games.shared.sprites import stamp

SPRITE_BANK, FONT_BANK = 0, 1
FONT = FontSheet(FONT_BANK, 0, 0)
GAP = 1
DRAWN: tuple[tuple[str, Rows], ...] = (
    ("Hailstone", HAILSTONE),
    ("Chip", CHIP),
    ("Shard", SHARD),
    ("Hail knot", KNOT),
    ("Dinghy", DINGHY),
    ("Smack", SMACK),
    ("Trawler", TRAWLER),
    ("Floe", FLOE),
    ("Keeper", KEEPER),
    ("Keeper with tea", PORTRAIT),
    ("Gull", GULL),
    ("Boat icon", BOAT_ICON),
    ("Window lit", WINDOW_LIT),
    ("Window dark", WINDOW_DARK),
    ("Lamp icon", LAMP_ICON),
    ("Maud", MAUD),
    ("Maud polish", MAUD_POLISH),
    ("Maud wave", MAUD_WAVE),
    ("Meg", MEG),
    ("Meg step", MEG_STEP),
    ("Herring", HERRING),
)


@dataclass(slots=True, frozen=True)
class Placement:
    name: str
    x: int
    rows: Rows

    @property
    def width(self) -> int:
        return len(self.rows[0])

    @property
    def height(self) -> int:
        return len(self.rows)


LEFTS = (0, *accumulate(len(rows[0]) + GAP for _, rows in DRAWN))
PLACEMENTS = tuple(Placement(name, left, rows) for (name, rows), left in zip(DRAWN, LEFTS))
BY_NAME = {placement.name: placement for placement in PLACEMENTS}
SPRITES = {placement.name: (SPRITE_BANK, placement.x, 0, placement.width, placement.height) for placement in PLACEMENTS}


def spot(name: str) -> Placement:
    return BY_NAME[name]


def install_sheet() -> None:
    for placement in PLACEMENTS:
        stamp(SPRITE_BANK, placement.x, 0, placement.rows, LEGEND)
    install_font(FONT)
