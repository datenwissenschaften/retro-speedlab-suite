from dataclasses import dataclass

from retrospeedlab.games.scarabogey import art, storyart
from retrospeedlab.games.scarabogey.palette import LEGEND
from retrospeedlab.games.shared.font import FontSheet, install_font
from retrospeedlab.games.shared.sprites import stamp

SPRITE_BANK = 0
FONT = FontSheet(1, 0, 0)


@dataclass(slots=True, frozen=True)
class Placement:
    name: str
    bank: int
    x: int
    y: int
    rows: art.Rows

    @property
    def width(self) -> int:
        return len(self.rows[0])

    @property
    def height(self) -> int:
        return len(self.rows)


def strip(pieces: tuple[tuple[str, art.Rows], ...], bank: int, top: int) -> list[Placement]:
    placements: list[Placement] = []
    x = 0
    for name, rows in pieces:
        placements.append(Placement(name, bank, x, top, rows))
        x += len(rows[0])
    return placements


PIECES = (
    ("Kessa", art.KESSA_A),
    ("KessaStride", art.KESSA_B),
    ("KessaHop", art.KESSA_HOP),
    ("Portrait", art.PORTRAIT),
    ("Trophy", art.TROPHY),
    ("Daisy", art.DAISY),
    ("Rosebud", art.ROSEBUD),
)
STORY_PIECES = (
    ("Gran", storyart.GRAN),
    ("Gran glad", storyart.GRAN_GLAD),
    ("Gran sad", storyart.GRAN_SAD),
    ("Ladybird", storyart.LADYBIRD),
    ("Ladybird ha", storyart.LADYBIRD_HA),
    ("Snail", storyart.SNAIL),
    ("Kazoo", storyart.KAZOO),
)
STORY_TOP = 16
PLACEMENTS = (*strip(PIECES, SPRITE_BANK, 0), *strip(STORY_PIECES, SPRITE_BANK, STORY_TOP))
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
