from dataclasses import dataclass

from retrospeedlab.games.blinkwisp import art, fen_art, story_art, tiles
from retrospeedlab.games.blinkwisp.palette import LEGEND
from retrospeedlab.games.shared.font import FontSheet, install_font
from retrospeedlab.games.shared.sprites import stamp

SPRITE_BANK, TILE_BANK = 0, 1
FONT = FontSheet(TILE_BANK, 0, 128)
CELL = 16
SMALL = 8
BOSS_CELL = 32

Frames = tuple[tuple[str, ...], ...]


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


def strip(names: tuple[str, ...], frames: Frames, bank: int, x: int, y: int, step: int) -> list[Placement]:
    if len(names) != len(frames):
        raise ValueError(f"{len(names)} names for {len(frames)} frames")
    return [Placement(name, bank, x + index * step, y, rows) for index, (name, rows) in enumerate(zip(names, frames))]


NELL_NAMES = (
    "Nell down",
    "Nell down step",
    "Nell up",
    "Nell up step",
    "Nell side",
    "Nell side stride",
    "Nell side pass",
    "Nell hurt",
)
SMALL_NAMES = (
    "Wisp 1",
    "Wisp 2",
    "Wisp 3",
    "Spark",
    "Spark fading",
    "Ember",
    "Ember fading",
    "Ash",
    "Ash fading",
    "Glint",
    "Glint fading",
    "Poof",
    "Poof fading",
    "Heart",
    "Empty heart",
)
SMALL_FRAMES = (
    *art.WISP_FRAMES,
    *art.SPARK_FRAMES,
    *art.EMBER_FRAMES,
    *art.ASH_FRAMES,
    *art.GLINT_FRAMES,
    *art.POOF_FRAMES,
    art.HEART_FULL,
    art.HEART_EMPTY,
)
TILE_NAMES = (
    "Floor",
    "Worn floor",
    "Wall top",
    "Wall face",
    "Pit lip",
    "Pit",
    "Grate",
    "Brazier",
    "Gate",
    "Mirror",
    "Timber",
    "Crystal",
    "Crystal glint",
)
TILE_FRAMES = (
    tiles.FLOOR,
    tiles.FLOOR_WORN,
    tiles.WALL_TOP,
    tiles.WALL_FACE,
    tiles.PIT_LIP,
    tiles.PIT_DEEP,
    tiles.GRATE,
    tiles.BRAZIER,
    tiles.GATE,
    tiles.MIRROR,
    tiles.TIMBER,
    tiles.CRYSTAL,
    tiles.CRYSTAL_GLINT,
)
FEN_NAMES = (
    "Fen awake",
    "Fen look",
    "Fen wide",
    "Fen sleepy",
    "Fen asleep",
    "Fen yawn",
    "Fen glad",
    "Fen",
    "Fen wave",
)
STORY_NAMES = ("Jar", "Lantern low", "Lantern", "Nell hum", "Nell promise")
STORY_FRAMES = (story_art.JAR, *story_art.LANTERN_FRAMES, *story_art.NELL_FRAMES)
PLACEMENTS = (
    *strip(NELL_NAMES, art.NELL_FRAMES, SPRITE_BANK, 0, 0, CELL),
    *strip(("Moth open", "Moth closed"), art.MOTH_FRAMES, SPRITE_BANK, 8 * CELL, 0, CELL),
    *strip(SMALL_NAMES, SMALL_FRAMES, SPRITE_BANK, 0, CELL, SMALL),
    *strip(("Flame 1", "Flame 2", "Flame 3"), tiles.FLAME_FRAMES, SPRITE_BANK, 0, 2 * CELL, CELL),
    *strip(("Gloam Moth open", "Gloam Moth closed"), art.GLOAM_FRAMES, SPRITE_BANK, 0, 3 * CELL, BOSS_CELL),
    *strip(TILE_NAMES, TILE_FRAMES, TILE_BANK, 0, 0, CELL),
    *strip(FEN_NAMES, (*fen_art.HEAD_FRAMES, *fen_art.BODY_FRAMES), SPRITE_BANK, 0, 5 * CELL, CELL),
    *strip(STORY_NAMES, STORY_FRAMES, SPRITE_BANK, 9 * CELL, 5 * CELL, CELL),
    *strip(
        ("Small jar", "Note", "Notes"), (story_art.SMALL_JAR, *story_art.NOTE_FRAMES), SPRITE_BANK, 0, 6 * CELL, SMALL
    ),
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
