import pyxel

from retrospeedlab.games.shared.font import text_width, write
from retrospeedlab.games.sumspire.palette import CLEAR_KEY, INK
from retrospeedlab.games.sumspire.sheet import FONT, spot
from retrospeedlab.games.sumspire.tuning import POWER_LIMIT

THOUSAND, TEN_THOUSAND, HUNDRED_THOUSAND, MILLION = 1_000, 10_000, 100_000, 1_000_000
OUTLINE = ((-1, 0), (1, 0), (0, -1), (0, 1), (1, 1))


def sprite(name: str, x: int, y: int, flip: bool) -> None:
    piece = spot(name)
    width = -piece.width if flip else piece.width
    pyxel.blt(x, y, piece.bank, piece.x, piece.y, width, piece.height, CLEAR_KEY)


def sprite_scaled(name: str, center_x: int, center_y: int, scale: float) -> None:
    piece = spot(name)
    left, top = center_x - piece.width // 2, center_y - piece.height // 2
    pyxel.blt(left, top, piece.bank, piece.x, piece.y, piece.width, piece.height, CLEAR_KEY, 0.0, scale)


def tinted(name: str, x: int, y: int, flip: bool, swaps: tuple[tuple[int, int], ...]) -> None:
    for source, target in swaps:
        pyxel.pal(source, target)
    sprite(name, x, y, flip)
    pyxel.pal()


def outlined(x: int, y: int, text: str, color: int, scale: int) -> None:
    for dx, dy in OUTLINE:
        write(FONT, x + dx * scale, y + dy * scale, text, INK, scale)
    write(FONT, x, y, text, color, scale)


def short_number(value: int) -> str:
    if value >= POWER_LIMIT:
        return "MAX"
    if value >= MILLION:
        return f"{value // MILLION}.{value % MILLION // (MILLION // 10)}M"
    if value >= HUNDRED_THOUSAND:
        return f"{value // THOUSAND}K"
    if value >= TEN_THOUSAND:
        return f"{value // THOUSAND}.{value % THOUSAND // 100}K"
    return str(value)


def centered(center_x: int, y: int, text: str, color: int, scale: int) -> None:
    outlined(center_x - text_width(text, scale) // 2, y, text, color, scale)


def screen_centered(y: int, text: str, color: int, scale: int) -> None:
    centered(pyxel.width // 2, y, text, color, scale)
