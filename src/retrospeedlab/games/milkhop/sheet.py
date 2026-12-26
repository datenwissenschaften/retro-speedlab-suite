from dataclasses import dataclass

from retrospeedlab.games.milkhop.art import (
    BARGE,
    BOTTLE,
    CART,
    DECK_TILE,
    DOOR_TILE,
    GOAT,
    HEART,
    MILA,
    MILA_FLAT,
    MILA_HOP,
    MILA_WINDUP,
    PATH_TILE,
    PUNT,
    QUAY_TILE,
    ROAD_TILE,
    SWAN,
    TRAM,
    Rows,
)
from retrospeedlab.games.milkhop.folk import STORY_ARTS
from retrospeedlab.games.milkhop.palette import LEGEND
from retrospeedlab.games.shared.font import FontSheet, install_font
from retrospeedlab.games.shared.sprites import stamp

SPRITE_BANK, FONT_BANK = 0, 1
FONT = FontSheet(FONT_BANK, 0, 0)
BANK_WIDTH = 256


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


ARTS = (
    ("Road", ROAD_TILE),
    ("Towpath", PATH_TILE),
    ("Quay", QUAY_TILE),
    ("Door", DOOR_TILE),
    ("Deck", DECK_TILE),
    ("Bottle", BOTTLE),
    ("Heart", HEART),
    ("Mila", MILA),
    ("Mila winding up", MILA_WINDUP),
    ("Mila hopping", MILA_HOP),
    ("Mila flattened", MILA_FLAT),
    ("Goat", GOAT),
    ("Swan", SWAN),
    ("Tram", TRAM),
    ("Cheese cart", CART),
    ("Punt", PUNT),
    ("Barge", BARGE),
    *STORY_ARTS,
)


def shelved(arts: tuple[tuple[str, Rows], ...]) -> tuple[Placement, ...]:
    placements: list[Placement] = []
    x = y = shelf = 0
    for name, rows in arts:
        if x + len(rows[0]) > BANK_WIDTH:
            x, y, shelf = 0, y + shelf, 0
        placements.append(Placement(name, SPRITE_BANK, x, y, rows))
        x, shelf = x + len(rows[0]), max(shelf, len(rows))
    return tuple(placements)


PLACEMENTS = shelved(ARTS)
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
