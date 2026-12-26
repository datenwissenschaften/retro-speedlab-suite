from dataclasses import dataclass

from retrospeedlab.games.fusehop import aviary
from retrospeedlab.games.fusehop.art import (
    CRATE,
    CRAWLER,
    CRAWLER_STEP,
    DARTER,
    DARTER_STEP,
    FUSE_ICON,
    FUSE_PICKUP,
    HERO,
    HERO_FLY,
    HERO_STEP,
    JAR,
    JAR_ICON,
    JAR_PICKUP,
    LIFE_ICON,
    LIFT,
    PIN,
    PIN_ICON,
    ROCK,
    SPIKES_DOWN,
    SPIKES_UP,
    Rows,
)
from retrospeedlab.games.fusehop.palette import LEGEND
from retrospeedlab.games.shared.font import FontSheet, install_font
from retrospeedlab.games.shared.sprites import stamp

SPRITE_BANK, FONT_BANK = 0, 1
FONT = FontSheet(FONT_BANK, 0, 0)
DIRECTION_NAMES = ("up", "down", "left", "right")
ACTOR_GAP = 16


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


def turned(rows: Rows) -> Rows:
    return tuple("".join(row[column] for row in reversed(rows)) for column in range(len(rows[0])))


def facings(rows: Rows) -> tuple[Rows, Rows, Rows, Rows]:
    right = turned(rows)
    down = turned(right)
    return rows, down, turned(down), right


def actor(name: str, rows: Rows, spot: tuple[int, int]) -> tuple[Placement, ...]:
    return tuple(
        Placement(f"{name} {direction}", SPRITE_BANK, spot[0] + index * ACTOR_GAP, spot[1], facing)
        for index, (direction, facing) in enumerate(zip(DIRECTION_NAMES, facings(rows), strict=True))
    )


PLACEMENTS = (
    Placement("Rock", SPRITE_BANK, 0, 0, ROCK),
    Placement("Crate", SPRITE_BANK, 16, 0, CRATE),
    Placement("Spikes down", SPRITE_BANK, 32, 0, SPIKES_DOWN),
    Placement("Spikes up", SPRITE_BANK, 48, 0, SPIKES_UP),
    Placement("Lift", SPRITE_BANK, 64, 0, LIFT),
    Placement("Jar", SPRITE_BANK, 80, 0, JAR),
    Placement("More jars", SPRITE_BANK, 96, 0, JAR_PICKUP),
    Placement("Quick fuse", SPRITE_BANK, 112, 0, FUSE_PICKUP),
    Placement("Jar icon", SPRITE_BANK, 128, 0, JAR_ICON),
    Placement("Fuse icon", SPRITE_BANK, 136, 0, FUSE_ICON),
    Placement("Life icon", SPRITE_BANK, 144, 0, LIFE_ICON),
    Placement("Pin", SPRITE_BANK, 160, 0, PIN),
    Placement("Pin icon", SPRITE_BANK, 152, 0, PIN_ICON),
    *actor("Ottie", HERO, (0, 16)),
    *actor("Ottie step", HERO_STEP, (64, 16)),
    *actor("Ottie fly", HERO_FLY, (128, 16)),
    *actor("Crawler", CRAWLER, (0, 32)),
    *actor("Crawler step", CRAWLER_STEP, (64, 32)),
    *actor("Darter", DARTER, (128, 32)),
    *actor("Darter step", DARTER_STEP, (192, 32)),
    *(
        Placement(name, SPRITE_BANK, index * ACTOR_GAP, 48, rows)
        for index, (name, rows) in enumerate(
            (
                ("Ottie stand", aviary.OTTIE),
                ("Ottie walk", aviary.OTTIE_STEP),
                ("Ottie sooty", aviary.OTTIE_SOOT),
                ("Ottie cheer", aviary.OTTIE_CHEER),
                ("Ottie blasted", aviary.OTTIE_FLY),
                ("Sunny", aviary.SUNNY),
                ("Sunny sing", aviary.SUNNY_SING),
                ("Sunny hide", aviary.SUNNY_HIDE),
                ("Sunny peek", aviary.SUNNY_PEEK),
                ("Teacup", aviary.TEACUP),
                ("Note", aviary.NOTE),
                ("Heart", aviary.HEART),
            )
        )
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
