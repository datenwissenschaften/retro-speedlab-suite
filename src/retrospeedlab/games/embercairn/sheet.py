from dataclasses import dataclass

from retrospeedlab.games.embercairn import art, story_art
from retrospeedlab.games.embercairn.palette import LEGEND
from retrospeedlab.games.shared.font import FontSheet, install_font
from retrospeedlab.games.shared.sprites import stamp

Rows = tuple[str, ...]
SPRITE_BANK, TILE_BANK = 0, 1
FONT = FontSheet(TILE_BANK, 0, 128)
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
    ("Wick down", art.WICK_DOWN),
    ("Wick up", art.WICK_UP),
    ("Wick side", art.WICK_SIDE),
    ("Wick hurt", art.WICK_HURT),
    ("Smudge", art.SMUDGE_A),
    ("Smudge squish", art.SMUDGE_B),
    ("Lurcher", art.LURCHER_A),
    ("Lurcher leap", art.LURCHER_B),
    ("Drowse", art.DROWSE_A),
    ("Drowse step", art.DROWSE_B),
    ("Cairn", art.CAIRN_LIT),
    ("Cold cairn", art.CAIRN_COLD),
    ("Hearth", art.HEARTH),
)
ICONS = (
    ("Ember", art.EMBER),
    ("Warmth", art.WARMTH_FULL),
    ("No warmth", art.WARMTH_EMPTY),
    ("Kindle", art.KINDLE_ICON),
    ("Wide ring", art.WIDEN_ICON),
    ("Updraft", art.GUST_ICON),
    ("Long stride", art.STRIDE_ICON),
    ("Deep pockets", art.POCKETS_ICON),
    ("Ember lure", art.LURE_ICON),
    ("Oak kindling", art.OAK_ICON),
    ("Warm heart", art.HEART_ICON),
    ("White fire", art.BLAZE_ICON),
    ("Broth", art.BROTH_ICON),
)
TILES = (
    ("Ground", art.GROUND_A),
    ("Ground tufted", art.GROUND_B),
    ("Tuft", art.TUFT),
    ("Rock", art.ROCK),
    ("Menhir", art.MENHIR),
)
PLACEMENTS = (
    *strip(CAST, SPRITE_BANK, 0),
    *strip(ICONS, SPRITE_BANK, 64),
    *strip(story_art.CAST, SPRITE_BANK, 96),
    *strip(story_art.PROPS, SPRITE_BANK, 112),
    *strip(TILES, TILE_BANK, 0),
)
BY_NAME = {placement.name: placement for placement in PLACEMENTS}
SPRITES = {
    placement.name: (placement.bank, placement.x, placement.y, placement.width, placement.height)
    for placement in PLACEMENTS
}
UPGRADE_ICONS = tuple(name for name, _ in ICONS[3:])
SCENERY_NAMES = ("Rock", "Tuft", "Menhir")


def spot(name: str) -> Placement:
    return BY_NAME[name]


def install_sheet() -> None:
    for placement in PLACEMENTS:
        stamp(placement.bank, placement.x, placement.y, placement.rows, LEGEND)
    install_font(FONT)
