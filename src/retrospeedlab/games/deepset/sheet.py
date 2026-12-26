from dataclasses import dataclass

from retrospeedlab.games.deepset import art
from retrospeedlab.games.deepset.art_boss import GRISTMOTHER, GRISTMOTHER_HIT
from retrospeedlab.games.deepset.art_story import STORY_ARTS
from retrospeedlab.games.deepset.palette import LEGEND
from retrospeedlab.games.shared.font import FontSheet, install_font
from retrospeedlab.games.shared.sprites import stamp

SPRITE_BANK, TILE_BANK = 0, 1
FONT = FontSheet(TILE_BANK, 0, 128)
FOE_ROW = 16
BOSS_ROW = 32
STORY_ROW = 80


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


TAM_NAMES = ("Tam stand", "Tam stride", "Tam pass", "Tam fall", "Tam dive", "Tam fire", "Tam hurt")
FOE_NAMES = (
    "Puff 1",
    "Puff 2",
    "Grub 1",
    "Grub 2",
    "Snapper 1",
    "Snapper 2",
    "Flit 1",
    "Flit 2",
    "Spitter 1",
    "Spitter 2",
    "Stone",
    "Glob",
    "Pellet",
)
FOE_FRAMES = (
    art.PUFF_A,
    art.PUFF_B,
    art.GRUB_A,
    art.GRUB_B,
    art.SNAPPER_A,
    art.SNAPPER_B,
    art.FLIT_A,
    art.FLIT_B,
    art.SPITTER_A,
    art.SPITTER_B,
    art.BLOCK,
    art.GLOB,
    art.PELLET,
)
TILE_NAMES = (
    "Rock A",
    "Rock B",
    "Rock deep",
    "Spikes",
    "Slag 1",
    "Slag 2",
    "Crumble",
    "Ledge",
    "Mortar",
    "Lantern lit",
    "Lantern dark",
    "Heart",
    "Heart empty",
    "Pip",
    "Pip empty",
    "Skull",
)
TILE_FRAMES = (
    art.ROCK_A,
    art.ROCK_B,
    art.ROCK_DEEP,
    art.SPIKES,
    art.SLAG_A,
    art.SLAG_B,
    art.CRUMBLE,
    art.LEDGE,
    art.MORTAR,
    art.LANTERN_LIT,
    art.LANTERN_DARK,
    art.HEART,
    art.HEART_EMPTY,
    art.PIP,
    art.PIP_EMPTY,
    art.SKULL,
)
PLACEMENTS = (
    *strip(TAM_NAMES, art.TAM_FRAMES, SPRITE_BANK, (0, 0)),
    *strip(FOE_NAMES, FOE_FRAMES, SPRITE_BANK, (0, FOE_ROW)),
    *strip(("Gristmother", "Gristmother hit"), (GRISTMOTHER, GRISTMOTHER_HIT), SPRITE_BANK, (0, BOSS_ROW)),
    *strip(tuple(name for name, _ in STORY_ARTS), tuple(rows for _, rows in STORY_ARTS), SPRITE_BANK, (0, STORY_ROW)),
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
