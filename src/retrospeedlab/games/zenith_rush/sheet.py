from dataclasses import dataclass

from retrospeedlab.games.shared.font import FontSheet, install_font
from retrospeedlab.games.shared.sprites import stamp
from retrospeedlab.games.zenith_rush import art_bosses, art_foes, art_scenery, art_ship, art_story
from retrospeedlab.games.zenith_rush.bosses import BOSSES
from retrospeedlab.games.zenith_rush.palette import LEGEND
from retrospeedlab.games.zenith_rush.pixels import Rows

SPRITE_BANK, BOSS_BANK, SCENERY_BANK = 0, 1, 2
FONT = FontSheet(SCENERY_BANK, 0, 0)
CELL = 16
SMALL = 8
BOSS_WIDTH, BOSS_HEIGHT = 48, 32
BOSSES_PER_ROW = 2
SCENERY_TOP = 96
STORY_TOP = 48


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


def pair(name: str, frames: tuple[Rows, ...], x: int, y: int, step: int) -> list[Placement]:
    return strip((f"{name} 1", f"{name} 2"), frames, SPRITE_BANK, x, y, step)


SHIP_ROW = (
    *strip(
        ("Swiftlet", "Swiftlet bank left", "Swiftlet bank right"), art_ship.SWIFTLET_FRAMES, SPRITE_BANK, 0, 0, CELL
    ),
    *pair("Wake", art_ship.WAKE_FRAMES, 48, 0, 4),
    Placement("Life", SPRITE_BANK, 72, 0, art_ship.LIFE_ICON),
    *pair("Shot", art_ship.SHOT_FRAMES, 80, 0, 4),
    *pair("Pellet", art_ship.PELLET_FRAMES, 88, 0, 5),
    *pair("Orb", art_ship.ORB_FRAMES, 98, 0, 7),
    *pair("Needle", art_ship.NEEDLE_FRAMES, 112, 0, 3),
    *pair("Puff", art_ship.PUFF_FRAMES, 120, 0, SMALL),
    *pair("Tink", art_ship.TINK_FRAMES, 136, 0, SMALL),
    *pair("Fence node", art_foes.FENCE_NODE_FRAMES, 152, 0, 6),
    *pair("Reflected", art_ship.REFLECTED_FRAMES, 164, 0, 9),
)
FOE_SPRITES = (
    ("Gnat", art_foes.GNAT_FRAMES),
    ("Darter", art_foes.DARTER_FRAMES),
    ("Pod", art_foes.POD_FRAMES),
    ("Lancer", art_foes.LANCER_FRAMES),
    ("Shell", art_foes.SHELL_FRAMES),
    ("Turret", art_foes.TURRET_FRAMES),
    ("Storm", art_foes.STORM_FRAMES),
    ("Mine", art_foes.MINE_FRAMES),
)
FOE_ROW = tuple(
    placement
    for index, (name, frames) in enumerate(FOE_SPRITES)
    for placement in pair(name, frames, index * 2 * CELL, CELL, CELL)
)
BLAST_ROW = (
    *pair("Hauler", art_foes.HAULER_FRAMES, 0, 2 * CELL, 2 * CELL),
    *strip(("Boom 1", "Boom 2", "Boom 3"), art_ship.BOOM_FRAMES, SPRITE_BANK, 4 * CELL, 2 * CELL, CELL),
)
BOSS_ROW = tuple(
    Placement(
        f"{boss.sprite} {frame + 1}",
        BOSS_BANK,
        (index % BOSSES_PER_ROW) * 2 * BOSS_WIDTH + frame * BOSS_WIDTH,
        (index // BOSSES_PER_ROW) * BOSS_HEIGHT,
        rows,
    )
    for index, (boss, frames) in enumerate(zip(BOSSES, art_bosses.BOSS_ART))
    for frame, rows in enumerate(frames)
)
SCENERY_ROW = strip(
    tuple(name for name, _ in art_scenery.PIECES),
    tuple(rows for _, rows in art_scenery.PIECES),
    SCENERY_BANK,
    0,
    SCENERY_TOP,
    art_scenery.PIECE_WIDTH,
)
STORY_ROW = (
    *strip(("Parry idle", "Parry polish", "Parry salute"), art_story.PARRY_FRAMES, SPRITE_BANK, 0, STORY_TOP, CELL),
    *strip(
        ("Ada sit", "Ada look", "Ada give", "Ada stand", "Ada salute"),
        art_story.ADA_FRAMES,
        SPRITE_BANK,
        3 * CELL,
        STORY_TOP,
        CELL,
    ),
    Placement("Ada young", SPRITE_BANK, 8 * CELL, STORY_TOP, art_story.YOUNG_ADA),
    *strip(("Radio", "Radio on"), art_story.RADIO_FRAMES, SPRITE_BANK, 9 * CELL, STORY_TOP, CELL),
    Placement("Whistle", SPRITE_BANK, 11 * CELL, STORY_TOP, art_story.WHISTLE),
    *strip(("Note", "Notes"), art_story.NOTE_FRAMES, SPRITE_BANK, 11 * CELL + SMALL, STORY_TOP, SMALL),
)
PLACEMENTS = (*SHIP_ROW, *FOE_ROW, *BLAST_ROW, *BOSS_ROW, *SCENERY_ROW, *STORY_ROW)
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
