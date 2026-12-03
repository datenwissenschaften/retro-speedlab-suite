from dataclasses import dataclass

from retrospeedlab.games.goose_joust.codes import (
    CORMORANT,
    CROW,
    CYGNET,
    DIVE,
    DRAKE,
    HUNT,
    JACKDAW,
    PATROL,
    PIGEON,
    SWIM,
)
from retrospeedlab.games.goose_joust.palette import INK, MIST, MOSS, STONE, WHITE, WOOD


@dataclass(slots=True, frozen=True)
class Breed:
    name: str
    top_speed: int
    lift: int
    cadence: int
    habit: int
    points: int
    feather: int


BREEDS = {
    DRAKE: Breed("DRAKE", 16, 17, 26, PATROL, 50, MOSS),
    JACKDAW: Breed("JACKDAW", 24, 19, 18, HUNT, 75, STONE),
    PIGEON: Breed("PIGEON", 28, 17, 13, PATROL, 50, MIST),
    CROW: Breed("CROW", 26, 20, 20, DIVE, 100, INK),
    CORMORANT: Breed("CORMORANT", 22, 21, 19, SWIM, 100, WOOD),
    CYGNET: Breed("CYGNET", 22, 19, 17, HUNT, 75, WHITE),
}
