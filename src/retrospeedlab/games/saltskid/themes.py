from dataclasses import dataclass

from retrospeedlab.games.saltskid.palette import (
    CREAM,
    DUSK,
    GOLD,
    HAZE,
    NIGHT,
    OCHRE,
    ORANGE,
    RED,
    ROSE,
    SALT,
    SAND,
    SLATE,
    TEAL,
    UMBER,
)


@dataclass(slots=True, frozen=True)
class Theme:
    sand: int
    ripple: int
    speck: int
    salt: int
    crack: int
    kerb: int
    rock: int
    rock_light: int
    rock_dark: int


THEMES = (
    Theme(SAND, OCHRE, CREAM, SALT, HAZE, RED, SLATE, HAZE, DUSK),
    Theme(CREAM, SAND, SALT, SALT, SLATE, ORANGE, OCHRE, SAND, UMBER),
    Theme(CREAM, HAZE, SALT, SALT, HAZE, TEAL, HAZE, SALT, SLATE),
    Theme(SAND, CREAM, GOLD, SALT, HAZE, ROSE, DUSK, SLATE, NIGHT),
    Theme(OCHRE, UMBER, SAND, SALT, HAZE, RED, UMBER, OCHRE, NIGHT),
    Theme(DUSK, NIGHT, SLATE, SALT, HAZE, GOLD, SLATE, HAZE, NIGHT),
)
