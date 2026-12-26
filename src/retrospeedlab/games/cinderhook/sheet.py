from dataclasses import dataclass

from retrospeedlab.games.cinderhook import art
from retrospeedlab.games.cinderhook.folk import STORY_FRAMES, STORY_NAMES
from retrospeedlab.games.cinderhook.palette import LEGEND
from retrospeedlab.games.shared.font import FontSheet, install_font
from retrospeedlab.games.shared.sprites import stamp

SPRITE_BANK, TILE_BANK, BACKDROP_BANK = 0, 1, 2
FONT = FontSheet(TILE_BANK, 0, 128)
ROW_HEIGHT = 24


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


FLICK_NAMES = ("Flick stand", "Flick stride", "Flick pass", "Flick air", "Flick swing")
GEAR_NAMES = ("Ring", "Frayed ring", "Lantern", "Spool", "Brazier", "Hook")
GEAR_FRAMES = (art.RING, art.FRAYED_RING, art.LANTERN, art.SPOOL, art.BRAZIER, art.HOOK)
TILE_NAMES = ("Roof cap", "Wall A", "Wall B", "Window", "Nails", "Match icon", "Chain icon")
PLACEMENTS = (
    *strip(FLICK_NAMES, art.FLICK_FRAMES, SPRITE_BANK, (0, 0)),
    *strip(GEAR_NAMES, GEAR_FRAMES, SPRITE_BANK, (0, ROW_HEIGHT)),
    *strip(TILE_NAMES, art.TILE_FRAMES, TILE_BANK, (0, 0)),
    *strip(STORY_NAMES, STORY_FRAMES, SPRITE_BANK, (0, 2 * ROW_HEIGHT)),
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
