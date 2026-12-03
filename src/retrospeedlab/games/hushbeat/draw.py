import pyxel

from retrospeedlab.games.hushbeat.palette import CLEAR_KEY
from retrospeedlab.games.hushbeat.sheet import spot
from retrospeedlab.games.hushbeat.tuning import COLUMNS, PLAYFIELD_TOP, TILE


def sprite(name: str, x: int, y: int, mirrored: bool) -> None:
    placement = spot(name)
    width = -placement.width if mirrored else placement.width
    pyxel.blt(x, y, placement.bank, placement.x, placement.y, width, placement.height, CLEAR_KEY)


def sprite_rows(name: str, x: int, y: int, first_row: int) -> None:
    placement = spot(name)
    height = placement.height - first_row
    pyxel.blt(
        x, y + first_row, placement.bank, placement.x, placement.y + first_row, placement.width, height, CLEAR_KEY
    )


def scaled_sprite(name: str, center: tuple[int, int], scale: float) -> None:
    placement = spot(name)
    left, top = center[0] - placement.width // 2, center[1] - placement.height // 2
    pyxel.blt(
        left, top, placement.bank, placement.x, placement.y, placement.width, placement.height, CLEAR_KEY, 0, scale
    )


def faded(alpha: float) -> None:
    pyxel.dither(max(0.0, min(1.0, alpha)))


def solid() -> None:
    pyxel.dither(1.0)


def cell_origin(cell: int) -> tuple[int, int]:
    return cell % COLUMNS * TILE, PLAYFIELD_TOP + cell // COLUMNS * TILE


def lerp(start: int, end: int, progress: float) -> int:
    return round(start + (end - start) * progress)
