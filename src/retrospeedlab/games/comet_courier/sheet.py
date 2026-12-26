from dataclasses import dataclass

from retrospeedlab.games.comet_courier import art, tiles
from retrospeedlab.games.comet_courier.palette import LEGEND
from retrospeedlab.games.shared.font import FontSheet, install_font
from retrospeedlab.games.shared.sprites import stamp

SPRITE_BANK, TILE_BANK, BACKDROP_BANK = 0, 1, 2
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


PIP_NAMES = (
    "Pip idle",
    "Pip idle 2",
    "Pip run 1",
    "Pip run 2",
    "Pip run 3",
    "Pip jump",
    "Pip fall",
    "Pip hurt",
    "Pip dash",
)
FOE_ROW = (
    *strip(("Boltbug walk 1", "Boltbug walk 2"), art.BUG_FRAMES, SPRITE_BANK, 0, CELL, CELL),
    *strip(("Hoverpuff 1", "Hoverpuff 2"), art.PUFF_FRAMES, SPRITE_BANK, 2 * CELL, CELL, CELL),
    *strip(("Sparkpot", "Sparkpot firing"), art.POT_FRAMES, SPRITE_BANK, 4 * CELL, CELL, CELL),
    *strip(("Comet orb", "Comet orb glow", "Comet orb used"), art.ORB_FRAMES, SPRITE_BANK, 6 * CELL, CELL, CELL),
)
GOAL_ROW = (
    Placement("Mailbox goal", SPRITE_BANK, 0, 2 * CELL, art.MAILBOX),
    *strip(
        ("Checkpoint", "Checkpoint reached 1", "Checkpoint reached 2"),
        art.FLAG_FRAMES,
        SPRITE_BANK,
        CELL,
        2 * CELL,
        CELL,
    ),
)
SMALL_ROW = strip(
    ("Star shard", "Star shard glint", "Heart", "Empty heart", "Extra life", "Spark bolt", "Spark bolt flicker"),
    (*art.GEM_FRAMES, art.HEART_FULL, art.HEART_EMPTY, art.LIFE_ICON, *art.SHOT_FRAMES),
    SPRITE_BANK,
    4 * CELL,
    2 * CELL,
    SMALL,
)
SPARK_ROW = strip(
    ("Dust", "Dust fading", "Sparkle", "Sparkle fading", "Burst", "Explosion", "Smoke", "Flame", "Ember", "Rock chips"),
    (*art.DUST_FRAMES, *art.STAR_FRAMES, *art.BOOM_FRAMES, *art.FLAME_FRAMES, art.CHIP_FRAME),
    SPRITE_BANK,
    4 * CELL,
    2 * CELL + SMALL,
    SMALL,
)
BOSS_ROW = strip(
    ("Ironmaw stomp 1", "Ironmaw stomp 2", "Ironmaw stunned"), art.IRONMAW_FRAMES, SPRITE_BANK, 0, 4 * CELL, BOSS_CELL
)
STORY_ROW = (
    *strip(
        ("Parcel", "Alarm clock", "Alarm clock ring", "Music box", "Music box turn"),
        (art.PARCEL, *art.ALARM_FRAMES, *art.MUSIC_BOX_FRAMES),
        SPRITE_BANK,
        0,
        6 * CELL,
        CELL,
    ),
    *strip(
        ("Letter", "Note", "Notes", "Teacup", "Card"),
        (art.LETTER, *art.NOTE_FRAMES, art.TEACUP, art.CARD),
        SPRITE_BANK,
        5 * CELL,
        6 * CELL,
        SMALL,
    ),
    Placement("Ninety", SPRITE_BANK, 5 * CELL, 6 * CELL + SMALL, art.NINETY),
)
CAST_ROW = (
    *strip(("Mrs Odd", "Mrs Odd sad", "Mrs Odd glad", "Mrs Odd reach"), art.ODD_FRAMES, SPRITE_BANK, 0, 7 * CELL, CELL),
    Placement("Pip promise", SPRITE_BANK, 4 * CELL, 7 * CELL, art.PIP_PROMISE),
    Placement("Teapot", SPRITE_BANK, 6 * CELL, 7 * CELL, art.TEAPOT),
)
TILE_ROW = strip(
    ("Rooftop", "Wall", "Crate", "Girder", "Spikes", "Spring", "Comet rock", "Lit window"),
    (tiles.ROOF, tiles.FILL, tiles.CRATE, tiles.GIRDER, tiles.SPIKES, tiles.SPRING, tiles.ROCK, tiles.WINDOW),
    TILE_BANK,
    0,
    0,
    CELL,
)
PLACEMENTS = (
    *strip(PIP_NAMES, art.PIP_FRAMES, SPRITE_BANK, 0, 0, CELL),
    *FOE_ROW,
    *GOAL_ROW,
    *SMALL_ROW,
    *SPARK_ROW,
    *BOSS_ROW,
    *STORY_ROW,
    *CAST_ROW,
    *TILE_ROW,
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
