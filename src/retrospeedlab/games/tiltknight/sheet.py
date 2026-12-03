from dataclasses import dataclass

from retrospeedlab.games.shared.font import FontSheet, install_font
from retrospeedlab.games.shared.sprites import stamp
from retrospeedlab.games.tiltknight.art import DIM_SHIELD, RED_SHIELD, SHIELD, TATU, Rows
from retrospeedlab.games.tiltknight.palette import LEGEND

SPRITE_BANK, FONT_BANK = 0, 1
FONT = FontSheet(FONT_BANK, 0, 0)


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


PLACEMENTS = (
    Placement("Sir Tatu", SPRITE_BANK, 0, 0, TATU),
    Placement("Lit shield", SPRITE_BANK, 16, 0, SHIELD),
    Placement("Dark shield", SPRITE_BANK, 24, 0, DIM_SHIELD),
    Placement("Red shield", SPRITE_BANK, 32, 0, RED_SHIELD),
)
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
