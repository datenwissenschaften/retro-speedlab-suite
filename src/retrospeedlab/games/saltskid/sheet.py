from dataclasses import dataclass

from retrospeedlab.games.saltskid import art, figures
from retrospeedlab.games.saltskid.palette import LEGEND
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
    ("Pell", art.PELL),
    ("Rusk", art.RUSK),
    ("Vell", art.VELL),
    ("Cobb", art.COBB),
    ("Marshal", art.MARSHAL),
    ("Trophy", art.TROPHY),
    ("Flag", art.FLAG),
    ("Gust", art.GUST),
)
CAST_NAMES = (
    ("Pell stand", "Pell blink", "Pell walk 1", "Pell walk 2", "Pell sit", "Pell stitch", "Pell cheer", "Pell down"),
    ("Rosa", "Rosa sing", "Rosa sad", "Rosa glad"),
    ("Marshal stand", "Marshal walk", "Marshal laugh 1", "Marshal laugh 2"),
)
CAST = tuple(
    (name, rows)
    for names, frames in zip(CAST_NAMES, (figures.PELL_ROWS, figures.ROSA_ROWS, figures.MARSHAL_ROWS), strict=True)
    for name, rows in zip(names, frames, strict=True)
)
CLOSE_UPS = (
    ("Pell bare", figures.PELL_BARE),
    ("Pell downcast", figures.PELL_DOWNCAST),
    ("Note", figures.NOTE),
    ("Heart", figures.HEART),
)
PLACEMENTS = (*strip(PIECES, SPRITE_BANK, 0), *strip(CAST, SPRITE_BANK, 16), *strip(CLOSE_UPS, SPRITE_BANK, 32))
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
