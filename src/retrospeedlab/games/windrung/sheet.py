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
from retrospeedlab.games.windrung.castart import BRISA, BRISA_STEP, BRISA_WAVE, NINA, NINA_BOW
from retrospeedlab.games.windrung.dadart import DAD, DAD_LAUGH, DAD_PHOTO, DAD_SIT
from retrospeedlab.games.windrung.palette import LEGEND
from retrospeedlab.games.windrung.propart import HARP, NINA_MOON, NINA_MOON_UP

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
    Placement("Brisa", SPRITE_BANK, 0, 96, BRISA),
    Placement("Brisa step", SPRITE_BANK, 16, 96, BRISA_STEP),
    Placement("Brisa wave", SPRITE_BANK, 32, 96, BRISA_WAVE),
    Placement("Nina", SPRITE_BANK, 48, 96, NINA),
    Placement("Nina bow", SPRITE_BANK, 64, 96, NINA_BOW),
    Placement("Nina moon", SPRITE_BANK, 80, 96, NINA_MOON),
    Placement("Nina moon up", SPRITE_BANK, 96, 96, NINA_MOON_UP),
    Placement("Harp", SPRITE_BANK, 112, 96, HARP),
    Placement("Dad", SPRITE_BANK, 0, 120, DAD),
    Placement("Dad photo", SPRITE_BANK, 16, 120, DAD_PHOTO),
    Placement("Dad laugh", SPRITE_BANK, 32, 120, DAD_LAUGH),
    Placement("Dad sit", SPRITE_BANK, 48, 120, DAD_SIT),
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
