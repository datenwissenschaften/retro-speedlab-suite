from dataclasses import dataclass

from retrospeedlab.games.shared.font import FontSheet, install_font
from retrospeedlab.games.shared.sprites import stamp
from retrospeedlab.games.tiltknight.art import DIM_SHIELD, RED_SHIELD, SHIELD, TATU, Rows
from retrospeedlab.games.tiltknight.palette import LEGEND
from retrospeedlab.games.tiltknight.storyart import (
    CRUST,
    HEART,
    LOAF,
    NOTE,
    PUDDICK,
    PUDDICK_AWAKE,
    PUDDICK_DOZE,
    PUDDICK_KNEAD,
    PUDDICK_WAVE,
    PUDDICK_YAWN,
    TATU_BALL,
    TATU_LUTE,
    TATU_STEP,
    TATU_STRUM,
)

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
    Placement("Sir Tatu step", SPRITE_BANK, 0, 16, TATU_STEP),
    Placement("Sir Tatu lute", SPRITE_BANK, 16, 16, TATU_LUTE),
    Placement("Sir Tatu strum", SPRITE_BANK, 32, 16, TATU_STRUM),
    Placement("Sir Tatu curled", SPRITE_BANK, 48, 16, TATU_BALL),
    Placement("Crust", SPRITE_BANK, 64, 16, CRUST),
    Placement("Loaf", SPRITE_BANK, 72, 16, LOAF),
    Placement("Note", SPRITE_BANK, 84, 16, NOTE),
    Placement("Heart", SPRITE_BANK, 90, 16, HEART),
    Placement("Mrs Puddick", SPRITE_BANK, 0, 40, PUDDICK),
    Placement("Mrs Puddick kneads", SPRITE_BANK, 16, 40, PUDDICK_KNEAD),
    Placement("Mrs Puddick yawns", SPRITE_BANK, 32, 40, PUDDICK_YAWN),
    Placement("Mrs Puddick dozes", SPRITE_BANK, 48, 40, PUDDICK_DOZE),
    Placement("Mrs Puddick waves", SPRITE_BANK, 64, 40, PUDDICK_WAVE),
    Placement("Mrs Puddick wide awake", SPRITE_BANK, 80, 40, PUDDICK_AWAKE),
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
