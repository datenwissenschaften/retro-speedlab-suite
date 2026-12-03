from dataclasses import dataclass

from retrospeedlab.games.shared.font import FontSheet, install_font
from retrospeedlab.games.shared.sprites import stamp
from retrospeedlab.games.sumspire import art, tiles
from retrospeedlab.games.sumspire.blob import Rows
from retrospeedlab.games.sumspire.palette import LEGEND
from retrospeedlab.games.sumspire.tuning import BODY_SIZES

SPRITE_BANK, TILE_BANK = 0, 1
FONT = FontSheet(TILE_BANK, 0, 64)
CELL = 16
SMALL = 8
GLUB_ROWS = (0, 16, 35)
SIZE_NAMES = ("small", "medium", "large")
FOE_ROW, WARDEN_ROW, KING_ROW, ITEM_ROW = 60, 76, 100, 140
WARDEN_SIZE = 24
KING_WIDTH = 48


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


def strip(names: tuple[str, ...], frames: tuple[Rows, ...], bank: int, x: int, y: int, step: int) -> list[Placement]:
    if len(names) != len(frames):
        raise ValueError(f"{len(names)} names for {len(frames)} frames")
    return [Placement(name, bank, x + index * step, y, rows) for index, (name, rows) in enumerate(zip(names, frames))]


def glub_name(size: int, pose: str) -> str:
    return f"Glub {SIZE_NAMES[size]} {pose}"


def glub_row(size: int) -> list[Placement]:
    frames = tuple(art.glub_pose(size, pose, BODY_SIZES[size]) for pose in art.GLUB_POSES)
    names = tuple(glub_name(size, pose) for pose in art.GLUB_POSES)
    return strip(names, frames, SPRITE_BANK, 0, GLUB_ROWS[size], art.GLUB_CANVASES[size][0])


FOE_ART = (
    ("Puffcap", art.PUFFCAP),
    ("Scuttle", art.SCUTTLE),
    ("Boing", art.BOING),
    ("Flitter", art.FLITTER),
    ("Grubling", art.GRUBLING),
)
FOE_PLACEMENTS = [
    placement
    for index, (name, frames) in enumerate(FOE_ART)
    for placement in strip((f"{name} 1", f"{name} 2"), frames, SPRITE_BANK, index * 2 * CELL, FOE_ROW, CELL)
]
SPARK_NAMES = ("Dust", "Dust fading", "Star", "Star fading", "Crumb", "Crumb fading", "Ring", "Ring fading")
KING_NAMES = ("Hoard King", "Hoard King gulp", "Hoard King afraid")
TILE_NAMES = ("Block", "Crumbling block", "Ledge", "Spikes", "Spring pad", "Backdrop")
TILE_ART = (tiles.BLOCK, tiles.CRUMBLE, tiles.LEDGE, tiles.SPIKES, tiles.SPRING, tiles.BACKDROP)
DOOR_NAMES = ("Open door", "Locked door", "Window")
DOOR_ART = (tiles.OPEN_DOOR, tiles.LOCKED_DOOR, tiles.WINDOW)
PLACEMENTS = (
    *glub_row(0),
    *glub_row(1),
    *glub_row(2),
    *FOE_PLACEMENTS,
    *strip(("Warden 1", "Warden 2"), art.WARDEN, SPRITE_BANK, 0, WARDEN_ROW, WARDEN_SIZE),
    *strip(KING_NAMES, art.KING_FRAMES, SPRITE_BANK, 0, KING_ROW, KING_WIDTH),
    *strip(("Heart", "Empty heart"), (art.HEART_FULL, art.HEART_EMPTY), SPRITE_BANK, 0, ITEM_ROW, SMALL),
    *strip(SPARK_NAMES, art.SPARKS, SPRITE_BANK, 2 * SMALL, ITEM_ROW, SMALL),
    *strip(TILE_NAMES, TILE_ART, TILE_BANK, 0, 0, CELL),
    *strip(DOOR_NAMES, DOOR_ART, TILE_BANK, len(TILE_NAMES) * CELL, 0, CELL),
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
