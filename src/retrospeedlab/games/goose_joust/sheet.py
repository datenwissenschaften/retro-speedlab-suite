from dataclasses import dataclass

from retrospeedlab.games.goose_joust import art, brood
from retrospeedlab.games.goose_joust.palette import LEGEND
from retrospeedlab.games.shared.font import FontSheet, install_font
from retrospeedlab.games.shared.sprites import stamp

Rows = tuple[str, ...]
SPRITE_BANK, FONT_BANK = 0, 1
FONT = FontSheet(FONT_BANK, 0, 128)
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


def strip(drawings: tuple[tuple[str, Rows], ...], bank: int, top: int) -> list[Placement]:
    placements: list[Placement] = []
    x, y, row_height = 0, top, 0
    for name, rows in drawings:
        if x + len(rows[0]) > BANK_WIDTH:
            x, y, row_height = 0, y + row_height, 0
        placements.append(Placement(name, bank, x, y, rows))
        x, row_height = x + len(rows[0]), max(row_height, len(rows))
    return placements


CAST = (
    ("Goose glide", art.GOOSE_GLIDE),
    ("Goose flap", art.GOOSE_FLAP),
    ("Goose stand", art.GOOSE_STAND),
    ("Goose walk", art.GOOSE_WALK),
    ("Goose tumble", art.GOOSE_TUMBLE),
    ("Drake up", art.DRAKE_UP),
    ("Drake down", art.DRAKE_DOWN),
    ("Jackdaw up", art.JACKDAW_UP),
    ("Jackdaw down", art.JACKDAW_DOWN),
    ("Pigeon up", art.PIGEON_UP),
    ("Pigeon down", art.PIGEON_DOWN),
    ("Crow up", art.CROW_UP),
    ("Crow down", art.CROW_DOWN),
    ("Cormorant up", art.CORMORANT_UP),
    ("Cormorant down", art.CORMORANT_DOWN),
    ("Cormorant swim", art.CORMORANT_SWIM),
    ("Cygnet up", art.CYGNET_UP),
    ("Cygnet down", art.CYGNET_DOWN),
    ("Egg", art.EGG),
    ("Egg cracked", art.EGG_CRACKED),
    ("Life", art.LIFE),
)
BOSSES = (
    ("Queen up", art.QUEEN_UP),
    ("Queen down", art.QUEEN_DOWN),
)
STORY = (
    ("Mabel", brood.MABEL_STAND),
    ("Mabel walk", brood.MABEL_WALK),
    ("Mabel honk", brood.MABEL_HONK),
    ("Mabel flap", brood.MABEL_FLAP),
    ("Lily pad", brood.LILY_PAD),
    ("Gosling", brood.GOSLING),
    ("Gosling peep", brood.GOSLING_PEEP),
    ("Gosling hop", brood.GOSLING_HOP),
    ("Note", brood.NOTE),
    ("Heart", brood.HEART),
)
PLACEMENTS = (*strip(CAST, SPRITE_BANK, 0), *strip(BOSSES, SPRITE_BANK, 64), *strip(STORY, SPRITE_BANK, 160))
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
