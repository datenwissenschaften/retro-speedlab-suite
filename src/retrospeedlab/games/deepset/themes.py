from dataclasses import dataclass

from retrospeedlab.games.deepset.palette import (
    ASH,
    BONE,
    CLAY,
    GOLD,
    MOSS,
    NIGHT,
    ORANGE,
    PINE,
    PLUM,
    RED,
    SAND,
    SKY,
    STONE,
    TEAL,
    UMBER,
)

Pairs = tuple[tuple[int, int], ...]
DRIFT_UP, DRIFT_DOWN = -1, 1


@dataclass(slots=True, frozen=True)
class Theme:
    rock: Pairs
    hazard: Pairs
    crumble: Pairs
    edge: int
    haze: int
    glow: int
    mote: int
    drift: int


THEMES = (
    Theme(((ASH, SAND), (STONE, CLAY), (UMBER, UMBER)), (), (), MOSS, UMBER, MOSS, PINE, DRIFT_DOWN),
    Theme(
        ((ASH, ASH), (STONE, STONE), (UMBER, NIGHT)),
        ((ORANGE, TEAL), (GOLD, SKY), (RED, PINE)),
        ((SAND, ASH), (CLAY, STONE)),
        SKY,
        NIGHT,
        TEAL,
        SKY,
        DRIFT_DOWN,
    ),
    Theme(
        ((ASH, PLUM), (STONE, UMBER), (UMBER, NIGHT)),
        ((BONE, SKY), (ASH, TEAL), (STONE, UMBER)),
        ((SAND, PLUM), (CLAY, UMBER)),
        SKY,
        NIGHT,
        PLUM,
        MOSS,
        DRIFT_UP,
    ),
    Theme(
        ((ASH, CLAY), (STONE, UMBER), (UMBER, NIGHT)),
        (),
        ((SAND, ORANGE), (CLAY, RED)),
        ORANGE,
        UMBER,
        RED,
        ORANGE,
        DRIFT_UP,
    ),
    Theme(
        ((ASH, BONE), (STONE, ASH), (UMBER, STONE)),
        ((BONE, BONE), (ASH, SKY), (STONE, ASH)),
        ((SAND, SKY), (CLAY, TEAL)),
        SKY,
        STONE,
        SKY,
        BONE,
        DRIFT_DOWN,
    ),
    Theme(
        ((ASH, RED), (STONE, UMBER), (UMBER, NIGHT)),
        (),
        ((SAND, GOLD), (CLAY, ORANGE)),
        GOLD,
        UMBER,
        GOLD,
        GOLD,
        DRIFT_UP,
    ),
    Theme(((ASH, PLUM), (STONE, UMBER), (UMBER, NIGHT)), (), (), ORANGE, UMBER, RED, ORANGE, DRIFT_UP),
)
