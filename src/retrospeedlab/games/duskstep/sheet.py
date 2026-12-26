from dataclasses import dataclass

from retrospeedlab.games.duskstep.art import (
    AWNING,
    BLOCK,
    FOX_FALL,
    FOX_JUMP,
    FOX_RUN,
    FOX_STRIDE,
    HEART,
    MAGPIE_DOWN,
    MAGPIE_UP,
    PARCEL,
    PLANK,
    RAIL,
    ROOFTOP,
    SPIKES,
    WINDOW,
    Rows,
)
from retrospeedlab.games.duskstep.keepsake_art import BUTTON, CARD, LETTER, NOTE, POST_BAG, SHOE, SHOEBOX
from retrospeedlab.games.duskstep.palette import LEGEND
from retrospeedlab.games.duskstep.story_art import (
    MAGPIE_PERCH,
    MAGPIE_SING,
    SHOE_RUN,
    SHOE_STRIDE,
    SOCK_JUMP,
    SOCK_RUN,
    SOCK_STRIDE,
    VESPER_SIGH,
    VESPER_SIT,
)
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
    ("Rooftop", ROOFTOP),
    ("Bricks", BLOCK),
    ("Window", WINDOW),
    ("Awning", AWNING),
    ("Rail", RAIL),
    ("Spikes", SPIKES),
    ("Plank", PLANK),
    ("Vesper running", FOX_RUN),
    ("Vesper striding", FOX_STRIDE),
    ("Vesper jumping", FOX_JUMP),
    ("Vesper falling", FOX_FALL),
    ("Magpie wings up", MAGPIE_UP),
    ("Magpie wings down", MAGPIE_DOWN),
    ("Heart", HEART),
    ("Parcel", PARCEL),
    ("Vesper socks running", SOCK_RUN),
    ("Vesper socks striding", SOCK_STRIDE),
    ("Vesper socks jumping", SOCK_JUMP),
    ("Vesper shoes running", SHOE_RUN),
    ("Vesper shoes striding", SHOE_STRIDE),
    ("Vesper sitting", VESPER_SIT),
    ("Vesper sighing", VESPER_SIGH),
    ("Magpie perched", MAGPIE_PERCH),
    ("Magpie singing", MAGPIE_SING),
    ("Shoebox", SHOEBOX),
    ("Shoe", SHOE),
    ("Post bag", POST_BAG),
    ("Letter", LETTER),
    ("Card", CARD),
    ("Button", BUTTON),
    ("Note", NOTE),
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
