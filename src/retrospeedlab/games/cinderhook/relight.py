import pyxel

from retrospeedlab.games.cinderhook.backdrop import (
    FAR_BODY,
    FAR_SCREEN_Y,
    FAR_TOP,
    FAR_WINDOW,
    NEAR_BODY,
    NEAR_SCREEN_Y,
    NEAR_TOP,
    NEAR_WINDOW,
    layer,
)
from retrospeedlab.games.cinderhook.cast import HERO, LAB_INK, blit, sky
from retrospeedlab.games.cinderhook.draw import glow, sprite
from retrospeedlab.games.cinderhook.palette import CYAN, DUSK, FOG, GOLD, NIGHT, ORANGE, PLUM, SLATE
from retrospeedlab.games.cinderhook.props import flame
from retrospeedlab.games.shared.lab import draw_bricks

BRAZIERS = ((26, 140), (66, 126), (106, 134), (146, 116), (186, 108))
FIRST_LIGHT, LIGHT_EVERY = 30, 20
SPIRE = (230, 46)
WALL_Y = 176
DARK = ((FAR_BODY, DUSK), (FAR_WINDOW, DUSK))
DARKER = ((NEAR_BODY, NIGHT), (NEAR_WINDOW, NIGHT))


def town(clock: int) -> None:
    sky(4, clock)
    layer(FAR_TOP, FAR_SCREEN_Y, 0, DARK)
    layer(NEAR_TOP, NEAR_SCREEN_Y, 0, DARKER)
    pyxel.rect(SPIRE[0] - 5, SPIRE[1], 10, WALL_Y - SPIRE[1], PLUM)
    pyxel.tri(SPIRE[0] - 5, SPIRE[1], SPIRE[0] + 5, SPIRE[1], SPIRE[0], SPIRE[1] - 14, PLUM)
    for puff in range(-2, 3):
        pyxel.circ(SPIRE[0] + puff * 6, SPIRE[1] - 18 + abs(puff) * 2 + clock // 8 % 2, 5, SLATE)
    for drop in range(6):
        pyxel.pset(SPIRE[0] - 10 + drop * 4, SPIRE[1] - 8 + (clock + drop * 5) % 12, CYAN)
    for x, y in BRAZIERS:
        pyxel.rect(x - 14, y, 28, WALL_Y - y, NIGHT)
        pyxel.tri(x - 17, y, x + 17, y, x, y - 6, NIGHT)
    for index, (x, y) in enumerate(BRAZIERS):
        lit_at = FIRST_LIGHT + index * LIGHT_EVERY
        if clock >= lit_at:
            glow(x, y - 12, 14, ORANGE, 0.25)
            flame(x, y - 11, 4, clock + index)
        sprite("Brazier", x - 5, y - 10, False)
        since = clock - lit_at + LIGHT_EVERY
        if 0 <= since < LIGHT_EVERY:
            back_x, back_y = BRAZIERS[index - 1] if index else (x - 40, WALL_Y)
            hop = 4 * 24 * since * (LIGHT_EVERY - since) // (LIGHT_EVERY * LIGHT_EVERY)
            spark = (back_x + (x - back_x) * since // LIGHT_EVERY, back_y + (y - back_y) * since // LIGHT_EVERY - hop)
            glow(spark[0], spark[1] - 12, 5, ORANGE, 0.5)
            pyxel.circ(spark[0], spark[1] - 12, 1, GOLD)
    draw_bricks(LAB_INK, 0, WALL_Y, 96, pyxel.height)
    pyxel.rect(0, WALL_Y - 3, 96, 4, FOG)
    blit("Arlo", 44, WALL_Y + 10, False, HERO)
