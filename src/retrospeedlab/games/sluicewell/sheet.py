from dataclasses import dataclass

from retrospeedlab.games.shared.font import FontSheet, install_font
from retrospeedlab.games.shared.sprites import stamp
from retrospeedlab.games.sluicewell.art import BARGE, BLOCK_NAMES, BLOCKS, KEEPER, Rows
from retrospeedlab.games.sluicewell.palette import LEGEND, STONE_COLORS
from retrospeedlab.games.sluicewell.tuning import CELL

SPRITE_BANK, FONT_BANK = 0, 1
FONT = FontSheet(FONT_BANK, 0, 0)
FIGURE_ROW = 16
KEEPER_X = 32
SHADES = ("b", "h", "d")
LETTERS = {color: letter for letter, color in LEGEND.items()}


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


def tinted(template: Rows, colors: tuple[int, int, int]) -> Rows:
    letters = {shade: LETTERS[color] for shade, color in zip(SHADES, colors, strict=True)}
    return tuple("".join(letters[mark] for mark in row) for row in template)


BLOCK_PLACEMENTS = tuple(
    Placement(name, SPRITE_BANK, index * CELL, 0, tinted(template, colors))
    for index, (name, template, colors) in enumerate(zip(BLOCK_NAMES, BLOCKS, STONE_COLORS, strict=True))
)
PLACEMENTS = (
    *BLOCK_PLACEMENTS,
    Placement("Barge", SPRITE_BANK, 0, FIGURE_ROW, BARGE),
    Placement("Keeper", SPRITE_BANK, KEEPER_X, FIGURE_ROW, KEEPER),
)
BY_NAME = {placement.name: placement for placement in PLACEMENTS}
SPRITES = {
    placement.name: (placement.bank, placement.x, placement.y, placement.width, placement.height)
    for placement in PLACEMENTS
}


def spot(name: str) -> Placement:
    return BY_NAME[name]


def block_name(cell: int) -> str:
    return BLOCK_NAMES[cell - 1]


def install_sheet() -> None:
    for placement in PLACEMENTS:
        stamp(placement.bank, placement.x, placement.y, placement.rows, LEGEND)
    install_font(FONT)
