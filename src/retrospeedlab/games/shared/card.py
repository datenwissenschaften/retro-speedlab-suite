import pyxel

from retrospeedlab.games.shared.font import GLYPH_HEIGHT, FontSheet, text_width, write

CARD_PAD = 4


def draw_card(sheet: FontSheet, y: int, text: str, colors: tuple[int, int]) -> None:
    width = text_width(text, 1) + 2 * CARD_PAD
    left = (pyxel.width - width) // 2
    pyxel.rect(left, y - CARD_PAD, width, GLYPH_HEIGHT + 2 * CARD_PAD, colors[1])
    write(sheet, left + CARD_PAD, y, text, colors[0], 1)
