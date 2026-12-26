from dataclasses import dataclass

from retrospeedlab.games.drumfort import art_bits, art_folk, art_garrison, art_rust
from retrospeedlab.games.drumfort.palette import LEGEND
from retrospeedlab.games.drumfort.pixels import Rows
from retrospeedlab.games.shared.font import FontSheet, install_font
from retrospeedlab.games.shared.sprites import stamp

ACTOR_BANK, BITS_BANK, FONT_BANK = 0, 1, 2
FONT = FontSheet(FONT_BANK, 0, 0)
GAP = 2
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


def frames(name: str, rows: tuple[Rows, ...]) -> list[tuple[str, Rows]]:
    return [(f"{name} {index + 1}", frame) for index, frame in enumerate(rows)]


def shelf(bank: int, y: int, items: list[tuple[str, Rows]]) -> list[Placement]:
    placements: list[Placement] = []
    x = 0
    for name, rows in items:
        placements.append(Placement(name, bank, x, y, rows))
        x += len(rows[0]) + GAP
    if x - GAP > BANK_WIDTH:
        raise ValueError(f"The sprite shelf at y={y} in bank {bank} is {x - GAP} pixels wide")
    return placements


GARRISON_SHELF = shelf(
    ACTOR_BANK,
    0,
    [
        *frames("Winder", art_garrison.WINDER_FRAMES),
        *frames("Corker", art_garrison.CORKER_FRAMES),
        *frames("Bulwark", art_garrison.BULWARK_FRAMES),
        *frames("Sparker", art_garrison.SPARKER_FRAMES),
        *frames("Fuse", art_garrison.FUSE_FRAMES),
    ],
)
RUST_SHELF = shelf(
    ACTOR_BANK,
    24,
    [
        *frames("Nibbler", art_rust.NIBBLER_FRAMES),
        *frames("Scuttler", art_rust.SCUTTLER_FRAMES),
        *frames("Helmbug", art_rust.HELMBUG_FRAMES),
        ("Helm", art_rust.HELM),
        *frames("Skipper", art_rust.SKIPPER_FRAMES),
        *frames("Brute", art_rust.BRUTE_FRAMES),
    ],
)
BOSS_SHELF = shelf(ACTOR_BANK, 48, frames("Ferrox", art_rust.FERROX_FRAMES))
BITS_SHELF = shelf(
    BITS_BANK,
    0,
    [
        *frames("Pim", art_bits.PIM_FRAMES),
        *frames("Gear", art_bits.GEAR_FRAMES),
        ("Socket", art_bits.SOCKET),
        ("Cork", art_bits.CORK),
        ("Cog", art_bits.COG),
        ("Mini cog", art_bits.MINI_COG),
        ("Lock", art_bits.LOCK),
        ("Broken lock", art_bits.LOCK_BROKEN),
        ("Arrow up", art_bits.ARROW),
        ("Arrow down", art_bits.ARROW_DOWN),
    ],
)
EFFECT_SHELF = shelf(
    BITS_BANK,
    24,
    [
        *frames("Boom", art_bits.BOOM_FRAMES),
        *frames("Puff", art_bits.PUFF_FRAMES),
        *frames("Tink", art_bits.TINK_FRAMES),
        *frames("Shard", art_bits.SHARD_FRAMES),
        *frames("Dust", art_bits.DUST_FRAMES),
    ],
)
PIM_STORY_NAMES = ("Pim nightcap", "Pim oiling", "Pim yawn", "Pim tune 1", "Pim tune 2")
PIM_SIT_NAMES = ("Pim sit", "Pim sit low", "Pim sit tune 1", "Pim sit tune 2")
HEDGEHOG_NAMES = ("Bristle 1", "Bristle 2", "Bristle asleep", "Hoglet 1", "Hoglet 2", "Hoglet asleep")
STORY_SHELF = shelf(
    BITS_BANK,
    48,
    [
        *zip((*PIM_STORY_NAMES, *PIM_SIT_NAMES), art_folk.PIM_STORY, strict=True),
        *zip(HEDGEHOG_NAMES, art_folk.HEDGEHOGS, strict=True),
        ("Apple", art_folk.APPLE),
        ("Note", art_folk.NOTE),
        ("Nightcap", art_folk.NIGHTCAP),
    ],
)
PLACEMENTS = (*GARRISON_SHELF, *RUST_SHELF, *BOSS_SHELF, *BITS_SHELF, *EFFECT_SHELF, *STORY_SHELF)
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
