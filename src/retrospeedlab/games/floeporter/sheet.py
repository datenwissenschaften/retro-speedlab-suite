from dataclasses import dataclass

from retrospeedlab.games.floeporter.art import (
    CRATE,
    DOCK_TILE,
    ICE_TILE,
    ILKA_BACK,
    ILKA_FRONT,
    ILKA_SIDE,
    RIDGE_TILE,
    SNOW_TILE,
    THIN_TILE,
    Rows,
)
from retrospeedlab.games.floeporter.palette import LEGEND
from retrospeedlab.games.shared.font import FontSheet, install_font
from retrospeedlab.games.shared.sprites import stamp

SPRITE_BANK, FONT_BANK = 0, 1
FONT = FontSheet(FONT_BANK, 0, 0)
TILE = 16
DOCKED_LETTERS = str.maketrans({"p": "e"})


@dataclass(slots=True, frozen=True)
class Placement:
    name: str
    bank: int
    x: int
    y: int
    rows: Rows

    @property
    def width(self) -> int:
        return len(self.rows[0])

    @property
    def height(self) -> int:
        return len(self.rows)


def docked(rows: Rows) -> Rows:
    return tuple(row.translate(DOCKED_LETTERS) for row in rows)


ARTS = (
    ("Ice", ICE_TILE),
    ("Snow", SNOW_TILE),
    ("Thin ice", THIN_TILE),
    ("Ridge", RIDGE_TILE),
    ("Dock", DOCK_TILE),
    ("Crate", CRATE),
    ("Docked crate", docked(CRATE)),
    ("Ilka front", ILKA_FRONT),
    ("Ilka back", ILKA_BACK),
    ("Ilka side", ILKA_SIDE),
)
PLACEMENTS = tuple(Placement(name, SPRITE_BANK, index * TILE, 0, rows) for index, (name, rows) in enumerate(ARTS))
BY_NAME = {placement.name: placement for placement in PLACEMENTS}
SPRITES = {
    placement.name: (placement.bank, placement.x, placement.y, placement.width, placement.height)
    for placement in PLACEMENTS
}


def spot(name: str) -> Placement:
    return BY_NAME[name]


def install_sheet() -> None:
    for placement in PLACEMENTS:
        stamp(placement.bank, placement.x, placement.y, placement.rows, LEGEND)
    install_font(FONT)
