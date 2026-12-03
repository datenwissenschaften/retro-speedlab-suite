from dataclasses import dataclass

from retrospeedlab.games.shared.font import FontSheet, install_font
from retrospeedlab.games.shared.sprites import stamp
from retrospeedlab.games.windrung.art import (
    ANTENNA,
    BALLOON,
    BALLOON_VENT,
    BASKET,
    FLAG_UP,
    FLAME,
    FLAME_TALL,
    GULL,
    GULL_FLAP,
    ICE,
    LETTER_ICON,
    LETTER_SENT,
    LIFE_ICON,
    MAILBOX,
    SPIKE,
    THISTLE,
    WAVE,
    Rows,
)
from retrospeedlab.games.windrung.palette import LEGEND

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


def mirrored(rows: Rows) -> Rows:
    return tuple(row[::-1] for row in rows)


PLACEMENTS = (
    Placement("Balloon", SPRITE_BANK, 0, 64, BALLOON),
    Placement("Balloon vent", SPRITE_BANK, 24, 64, BALLOON_VENT),
    Placement("Flame", SPRITE_BANK, 32, 0, FLAME),
    Placement("Flame tall", SPRITE_BANK, 40, 0, FLAME_TALL),
    Placement("Basket", SPRITE_BANK, 48, 0, BASKET),
    Placement("Mailbox", SPRITE_BANK, 64, 0, MAILBOX),
    Placement("Flag", SPRITE_BANK, 76, 0, FLAG_UP),
    Placement("Gull left", SPRITE_BANK, 80, 0, GULL),
    Placement("Gull flap left", SPRITE_BANK, 96, 0, GULL_FLAP),
    Placement("Gull right", SPRITE_BANK, 80, 8, mirrored(GULL)),
    Placement("Gull flap right", SPRITE_BANK, 96, 8, mirrored(GULL_FLAP)),
    Placement("Life icon", SPRITE_BANK, 112, 0, LIFE_ICON),
    Placement("Letter", SPRITE_BANK, 120, 0, LETTER_ICON),
    Placement("Letter sent", SPRITE_BANK, 120, 8, LETTER_SENT),
    Placement("Thistle", SPRITE_BANK, 0, 32, THISTLE),
    Placement("Antenna", SPRITE_BANK, 16, 32, ANTENNA),
    Placement("Spike", SPRITE_BANK, 32, 32, SPIKE),
    Placement("Ice", SPRITE_BANK, 48, 32, ICE),
    Placement("Wave", SPRITE_BANK, 64, 32, WAVE),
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
