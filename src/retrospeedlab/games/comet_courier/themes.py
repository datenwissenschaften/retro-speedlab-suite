from dataclasses import dataclass

from retrospeedlab.games.comet_courier.palette import (
    BLACK,
    BLUE,
    BROWN,
    COMET,
    DUSK,
    EMBER,
    GOLD,
    NIGHT,
    RED,
    ROSE,
    SLATE,
    STEEL,
    VIOLET,
    WHITE,
)

FAR_BODY, FAR_WINDOW, NEAR_BODY, NEAR_WINDOW = VIOLET, GOLD, DUSK, EMBER
TILE_LIGHT, TILE_MID, TILE_DARK, TILE_ACCENT = STEEL, SLATE, DUSK, GOLD


@dataclass(slots=True, frozen=True)
class Theme:
    sky: tuple[int, ...]
    far: tuple[int, int]
    near: tuple[int, int]
    tiles: tuple[int, int, int, int]
    stars: bool
    lightning: bool
    sun: tuple[int, int, int] | None
    clouds: int | None

    def backdrop_colors(self) -> tuple[tuple[int, int], ...]:
        return (
            (FAR_BODY, self.far[0]),
            (FAR_WINDOW, self.far[1]),
            (NEAR_BODY, self.near[0]),
            (NEAR_WINDOW, self.near[1]),
        )

    def tile_colors(self) -> tuple[tuple[int, int], ...]:
        return tuple(zip((TILE_LIGHT, TILE_MID, TILE_DARK, TILE_ACCENT), self.tiles))


THEMES = (
    Theme(
        (NIGHT, DUSK, VIOLET, ROSE, EMBER),
        (DUSK, ROSE),
        (BLACK, GOLD),
        (ROSE, SLATE, DUSK, GOLD),
        True,
        False,
        (GOLD, EMBER, 150),
        ROSE,
    ),
    Theme(
        (BLACK, NIGHT, NIGHT, DUSK, VIOLET),
        (DUSK, COMET),
        (BLACK, ROSE),
        (COMET, SLATE, DUSK, ROSE),
        True,
        False,
        (WHITE, STEEL, 64),
        None,
    ),
    Theme(
        (BLACK, BLACK, BROWN, RED, EMBER),
        (BROWN, GOLD),
        (BLACK, EMBER),
        (EMBER, BROWN, BLACK, EMBER),
        False,
        False,
        (RED, BROWN, 80),
        BROWN,
    ),
    Theme(
        (BLUE, BLUE, BLUE, COMET, WHITE),
        (STEEL, WHITE),
        (SLATE, COMET),
        (WHITE, STEEL, SLATE, COMET),
        False,
        False,
        (WHITE, GOLD, 70),
        WHITE,
    ),
    Theme(
        (BLACK, NIGHT, DUSK, SLATE, VIOLET),
        (DUSK, VIOLET),
        (BLACK, GOLD),
        (GOLD, SLATE, DUSK, GOLD),
        True,
        True,
        None,
        SLATE,
    ),
    Theme(
        (BLACK, BLACK, BROWN, RED, RED),
        (BROWN, EMBER),
        (BLACK, RED),
        (EMBER, SLATE, BLACK, RED),
        False,
        False,
        None,
        None,
    ),
)
