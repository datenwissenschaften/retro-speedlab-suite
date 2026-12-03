from dataclasses import dataclass

from retrospeedlab.games.saltskid.palette import DUSK, GOLD, HAZE, OCHRE, ORANGE, RED, ROSE, SALT, SAND, SKY, TEAL


@dataclass(slots=True, frozen=True)
class Look:
    name: str
    portrait: str
    hull: int
    trim: int
    sail: int


PLAYER = 0
LOOKS = (
    Look("PELL", "Pell", TEAL, SKY, SALT),
    Look("RUSK", "Rusk", RED, ORANGE, HAZE),
    Look("VELL", "Vell", ROSE, SALT, HAZE),
    Look("COBB", "Cobb", OCHRE, SAND, HAZE),
    Look("MARSHAL", "Marshal", DUSK, GOLD, GOLD),
)
SAIL_COLORS = (HAZE, SKY, ORANGE, GOLD)
