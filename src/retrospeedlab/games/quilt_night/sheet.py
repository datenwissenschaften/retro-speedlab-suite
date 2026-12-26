from dataclasses import dataclass

from retrospeedlab.games.quilt_night import art, art_story
from retrospeedlab.games.quilt_night.palette import LEGEND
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
    rows: art.Rows

    @property
    def width(self) -> int:
        return len(self.rows[0])

    @property
    def height(self) -> int:
        return len(self.rows)


ARTS = (
    ("Moth open", art.MOTH_OPEN),
    ("Moth shut", art.MOTH_SHUT),
    ("Queen open", art.QUEEN_OPEN),
    ("Queen shut", art.QUEEN_SHUT),
    ("Bobbin", art.BOBBIN_A),
    ("Bobbin rolled", art.BOBBIN_B),
    ("Snips open", art.SNIPS_OPEN),
    ("Snips shut", art.SNIPS_SHUT),
    ("Pin", art.PIN),
    ("Thimble", art.THIMBLE),
    ("Spool", art.SPOOL),
    ("Gran asleep", art_story.GRAN_ASLEEP),
    ("Gran frown", art_story.GRAN_FROWN),
    ("Gran awake", art_story.GRAN_AWAKE),
    ("Gran laugh", art_story.GRAN_LAUGH),
    ("Bodkin", art_story.BODKIN),
    ("Clem", art_story.CLEM),
    ("Cuckoo", art_story.CUCKOO),
)


def shelved(arts: tuple[tuple[str, art.Rows], ...]) -> tuple[Placement, ...]:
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
