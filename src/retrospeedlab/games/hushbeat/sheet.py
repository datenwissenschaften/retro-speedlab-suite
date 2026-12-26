from dataclasses import dataclass

from retrospeedlab.games.hushbeat import art_cast as cast
from retrospeedlab.games.hushbeat import art_loot as loot
from retrospeedlab.games.hushbeat import art_props as props
from retrospeedlab.games.hushbeat import art_story as story
from retrospeedlab.games.hushbeat.palette import LEGEND
from retrospeedlab.games.shared.font import FontSheet, install_font
from retrospeedlab.games.shared.sprites import stamp

Rows = tuple[str, ...]
SPRITE_BANK, PROP_BANK, BIG_BANK = 0, 1, 2
FONT = FontSheet(PROP_BANK, 0, 128)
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


def strip(art: tuple[tuple[str, Rows], ...], bank: int, top: int) -> list[Placement]:
    placements: list[Placement] = []
    x, y, row_height = 0, top, 0
    for name, rows in art:
        if x + len(rows[0]) > BANK_WIDTH:
            x, y, row_height = 0, y + row_height, 0
        placements.append(Placement(name, bank, x, y, rows))
        x, row_height = x + len(rows[0]), max(row_height, len(rows))
    return placements


CHARACTERS = (
    ("Juno down", cast.JUNO_DOWN),
    ("Juno down step", cast.JUNO_DOWN_STEP),
    ("Juno up", cast.JUNO_UP),
    ("Juno up step", cast.JUNO_UP_STEP),
    ("Juno side", cast.JUNO_SIDE),
    ("Juno side step", cast.JUNO_SIDE_STEP),
    ("Juno caught", cast.JUNO_CAUGHT),
    ("Guard down", cast.GUARD_DOWN),
    ("Guard down step", cast.GUARD_DOWN_STEP),
    ("Guard up", cast.GUARD_UP),
    ("Guard up step", cast.GUARD_UP_STEP),
    ("Guard side", cast.GUARD_SIDE),
    ("Guard side step", cast.GUARD_SIDE_STEP),
)
LOOT = (
    ("Coin", loot.COIN),
    ("Coin edge", loot.COIN_EDGE),
    ("Gem", loot.GEM),
    ("Watch", loot.WATCH),
    ("Painting", loot.PAINTING),
    ("Gold", loot.GOLD),
    ("Tiara", loot.TIARA),
    ("Egg", loot.EGG),
    ("Crown", loot.CROWN),
)
PROPS = (
    ("Shelf", props.SHELF),
    ("Statue", props.STATUE),
    ("Lockers", props.LOCKERS),
    ("Crate", props.CRATE),
    ("Books", props.BOOKS),
    ("Pipes", props.PIPES),
    ("Case", props.CASE),
    ("Curtain", props.CURTAIN),
    ("Plant", props.PLANT),
    ("Rack", props.RACK),
    ("Bag icon", loot.BAG_ICON),
    ("Cuffs icon", loot.CUFFS_ICON),
    ("Note icon", loot.NOTE_ICON),
    ("Flame icon", loot.FLAME_ICON),
)
BIG = (
    ("Maestro", cast.MAESTRO),
    ("Maestro angry", cast.MAESTRO_ANGRY),
    ("Baton", cast.BATON),
)
PLACEMENTS = (
    *strip(CHARACTERS, SPRITE_BANK, 0),
    *strip(LOOT, SPRITE_BANK, 64),
    *strip(story.STORY_ART, SPRITE_BANK, 96),
    *strip(PROPS, PROP_BANK, 0),
    *strip(BIG, BIG_BANK, 0),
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
