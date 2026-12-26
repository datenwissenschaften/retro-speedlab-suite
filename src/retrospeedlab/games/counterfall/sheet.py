from dataclasses import dataclass

from retrospeedlab.games.counterfall import art
from retrospeedlab.games.counterfall.palette import LEGEND
from retrospeedlab.games.counterfall.story_art import STORY_FRAMES, STORY_NAMES
from retrospeedlab.games.shared.font import FontSheet, install_font
from retrospeedlab.games.shared.sprites import stamp

SPRITE_BANK, TILE_BANK = 0, 1
FONT = FontSheet(TILE_BANK, 0, 128)
SMALL = 8
WIDE = 16


@dataclass(slots=True, frozen=True)
class Placement:
    name: str
    bank: int
    x: int
    y: int
    rows: tuple[str, ...]

    @property
    def width(self) -> int:
        return len(self.rows[0])

    @property
    def height(self) -> int:
        return len(self.rows)


def strip(names: tuple[str, ...], frames: tuple[art.Rows, ...], bank: int, origin: tuple[int, int]) -> list[Placement]:
    if len(names) != len(frames):
        raise ValueError(f"{len(names)} names for {len(frames)} frames")
    x, y = origin
    placements: list[Placement] = []
    for name, rows in zip(names, frames):
        placements.append(Placement(name, bank, x, y, rows))
        x += len(rows[0])
    return placements


KIT_NAMES = ("Kit stand", "Kit stride", "Kit pass", "Kit fall")
TILE_NAMES = (
    "Wall A",
    "Wall B",
    "Wall deep",
    "Spike",
    "Bell",
    "Gate",
    "Plate",
    "Plate pressed",
    "Glass",
    "Belt 1",
    "Belt 2",
    "Belt 3",
    "Belt 4",
    "Skull",
    "Flip icon",
    "Pip full",
    "Pip empty",
)
TILE_FRAMES = (
    art.WALL_A,
    art.WALL_B,
    art.WALL_DEEP,
    art.SPIKE_UP,
    art.BELL,
    art.GATE,
    art.PLATE,
    art.PLATE_PRESSED,
    art.GLASS,
    *art.BELT_FRAMES,
    art.SKULL,
    art.FLIP_ICON,
    art.PIP_FULL,
    art.PIP_EMPTY,
)
PLACEMENTS = (
    *strip(KIT_NAMES, art.KIT_FRAMES, SPRITE_BANK, (0, 0)),
    *strip(("Ballast", "Ballast hot"), (art.BALLAST, art.BALLAST_HOT), SPRITE_BANK, (0, WIDE)),
    *strip(STORY_NAMES, STORY_FRAMES, SPRITE_BANK, (0, 2 * WIDE)),
    *strip(TILE_NAMES, TILE_FRAMES, TILE_BANK, (0, 0)),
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
