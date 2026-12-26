from dataclasses import dataclass

from retrospeedlab.games.keytooth import art, art_story
from retrospeedlab.games.keytooth import art_tiles as tiles
from retrospeedlab.games.keytooth.palette import LEGEND
from retrospeedlab.games.shared.font import FontSheet, install_font
from retrospeedlab.games.shared.sprites import stamp

Rows = tuple[str, ...]
SPRITE_BANK, TILE_BANK, BOSS_BANK = 0, 1, 2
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
    ("Tine down", art.TINE_DOWN),
    ("Tine up", art.TINE_UP),
    ("Tine side", art.TINE_SIDE),
    ("Tine bite", art.TINE_BITE),
    ("Tine hurt", art.TINE_HURT),
    ("Mite", art.MITE_A),
    ("Mite step", art.MITE_B),
    ("Shackle", art.SHACKLE),
    ("Peeper", art.PEEPER),
    ("Lockjaw open", art.LOCKJAW_OPEN),
    ("Lockjaw shut", art.LOCKJAW_SHUT),
)
ICONS = (
    ("Tooth", art.TOOTH),
    ("Socket", art.SOCKET),
    ("Fang", art.FANG_ICON),
    ("Coil", art.COIL_ICON),
    ("Wax", art.WAX_ICON),
    ("Gilt", art.GILT_ICON),
)
TILES = (
    ("Wall", tiles.WALL),
    ("Floor", tiles.FLOOR),
    ("Spikes", tiles.SPIKES),
    ("Stairs", tiles.STAIRS),
    ("Altar", tiles.ALTAR),
    ("Pedestal", tiles.PEDESTAL),
    ("Door", tiles.DOOR),
    ("Keyhole", tiles.KEYHOLE),
    ("Bars", tiles.BARS),
    ("Crate", tiles.CRATE),
    ("Candles", tiles.CANDLES),
    ("Bell", tiles.BELL),
    ("Safe", tiles.SAFE),
)
STORY_CAST = (
    ("Tine asleep", art_story.TINE_ASLEEP),
    ("Tine wink", art_story.TINE_WINK),
    ("Smudge", art_story.SMUDGE),
    ("Smudge flick", art_story.SMUDGE_FLICK),
    ("Smudge purr", art_story.SMUDGE_PURR),
    ("Smudge curl", art_story.SMUDGE_CURL),
    ("Kitten", art_story.KITTEN),
    ("Kitten hop", art_story.KITTEN_HOP),
    ("Ring key", art_story.RING_KEY),
)
PLACEMENTS = (
    *strip(CAST, SPRITE_BANK, 0),
    *strip(ICONS, SPRITE_BANK, 64),
    *strip(STORY_CAST, SPRITE_BANK, 80),
    *strip(TILES, TILE_BANK, 0),
    *strip((("Lockwarden", art.LOCKWARDEN),), BOSS_BANK, 0),
)
BY_NAME = {placement.name: placement for placement in PLACEMENTS}
SPRITES = {
    placement.name: (placement.bank, placement.x, placement.y, placement.width, placement.height)
    for placement in PLACEMENTS
}
RELIC_ICONS = ("Fang", "Coil", "Wax", "Gilt", "Tooth")


def spot(name: str) -> Placement:
    return BY_NAME[name]


def install_sheet() -> None:
    for placement in PLACEMENTS:
        stamp(placement.bank, placement.x, placement.y, placement.rows, LEGEND)
    install_font(FONT)
