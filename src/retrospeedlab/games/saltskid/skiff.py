from dataclasses import dataclass

from retrospeedlab.games.saltskid.layout import (
    AIR,
    AIR_TOTAL,
    BOOST,
    BUMP_TIMER,
    CHARGE,
    DRIFTING,
    HEADING,
    NODE,
    PROGRESS,
    SAIL_LEVEL,
    SKIFF_X,
    SKIFF_Y,
    SPEED,
    TRAVEL,
)
from retrospeedlab.games.saltskid.trig import cosine, scaled, sine, wrapped
from retrospeedlab.games.saltskid.tuning import CHARGE_LEVELS, SUBPIXELS
from retrospeedlab.games.shared.ram import Memory, set_triple, set_word, signed_triple, signed_word, triple, word

STERN = 6


@dataclass(slots=True)
class Skiff:
    x: int
    y: int
    heading: int
    travel: int
    speed: int
    charge: int
    boost: int
    air: int
    air_total: int
    drifting: int
    node: int
    progress: int
    bump: int
    sail: int

    @property
    def px(self) -> int:
        return self.x // SUBPIXELS

    @property
    def py(self) -> int:
        return self.y // SUBPIXELS

    @property
    def slip(self) -> int:
        return wrapped(self.heading - self.travel)

    def stern(self) -> tuple[int, int]:
        return self.px - scaled(cosine(self.heading), STERN), self.py - scaled(sine(self.heading), STERN)


def sail_level(charge: int) -> int:
    return sum(charge >= threshold for threshold in CHARGE_LEVELS)


def load_skiff(ram: Memory) -> Skiff:
    return Skiff(
        x=triple(ram, SKIFF_X),
        y=triple(ram, SKIFF_Y),
        heading=word(ram, HEADING),
        travel=word(ram, TRAVEL),
        speed=word(ram, SPEED),
        charge=word(ram, CHARGE),
        boost=ram[BOOST],
        air=ram[AIR],
        air_total=ram[AIR_TOTAL],
        drifting=ram[DRIFTING],
        node=signed_word(ram, NODE),
        progress=signed_triple(ram, PROGRESS),
        bump=ram[BUMP_TIMER],
        sail=ram[SAIL_LEVEL],
    )


def store_skiff(ram: bytearray, skiff: Skiff) -> None:
    set_triple(ram, SKIFF_X, skiff.x)
    set_triple(ram, SKIFF_Y, skiff.y)
    set_word(ram, HEADING, skiff.heading)
    set_word(ram, TRAVEL, skiff.travel)
    set_word(ram, SPEED, skiff.speed)
    set_word(ram, CHARGE, skiff.charge)
    ram[BOOST], ram[AIR], ram[AIR_TOTAL], ram[DRIFTING] = skiff.boost, skiff.air, skiff.air_total, skiff.drifting
    set_word(ram, NODE, skiff.node)
    set_triple(ram, PROGRESS, skiff.progress)
    ram[BUMP_TIMER], ram[SAIL_LEVEL] = skiff.bump, skiff.sail
