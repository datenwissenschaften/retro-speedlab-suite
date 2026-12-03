import pyxel

from retrospeedlab.games.deepset import layout as at
from retrospeedlab.games.deepset.boss import BODY_WIDTH, MAX_HP, SLAG_TOP, TALL
from retrospeedlab.games.deepset.codes import FINALE, LURK
from retrospeedlab.games.deepset.depths import in_nest
from retrospeedlab.games.deepset.draw import glow, sprite_rows
from retrospeedlab.games.deepset.palette import BONE, GOLD, INK, ORANGE, PLUM, RED, UMBER
from retrospeedlab.games.deepset.sheet import FONT
from retrospeedlab.games.deepset.tuning import FINALE_FRAMES, PLAYFIELD_TOP
from retrospeedlab.games.shared.font import write_shadowed

BUBBLES = 5
BUBBLE_SPREAD = 6
WARN_FRAMES = 30
BAR_LEFT, BAR_TOP, BAR_WIDTH = 82, 6, 150


def draw_bubbles(ram: bytes, camera: int, frame: int) -> None:
    x, surface = ram[at.BOSS_X], PLAYFIELD_TOP + SLAG_TOP - camera
    left = ram[at.BOSS_TIMER]
    for index in range(BUBBLES):
        rise = (frame * 2 + index * 7) % 12
        bx = x + (index - BUBBLES // 2) * BUBBLE_SPREAD
        pyxel.circb(bx, surface - rise // 2, 1 + index % 2, GOLD if index % 2 else ORANGE)
    if left < WARN_FRAMES and frame // 4 % 2:
        glow(x, surface, BODY_WIDTH // 2, RED, 0.35)
        write_shadowed(FONT, x - 2, surface - 20, "!", (RED, INK), 1)


def draw_queen(ram: bytes, camera: int, frame: int) -> None:
    if not in_nest(ram):
        return
    height = ram[at.BOSS_RISE]
    if ram[at.MODE] == FINALE:
        height = TALL * ram[at.MODE_TIMER] // FINALE_FRAMES
    if ram[at.BOSS_MODE] == LURK and ram[at.MODE] != FINALE:
        draw_bubbles(ram, camera, frame)
        return
    if not height:
        return
    top = PLAYFIELD_TOP + SLAG_TOP - height - camera
    flashing = ram[at.BOSS_FLASH] % 2 or (ram[at.MODE] == FINALE and frame // 3 % 2)
    name = "Gristmother hit" if flashing else "Gristmother"
    glow(ram[at.BOSS_X], top + height, BODY_WIDTH // 2 + 4, ORANGE, 0.3)
    sprite_rows(name, ram[at.BOSS_X] - BODY_WIDTH // 2, top, height)


def draw_queen_bar(ram: bytes) -> None:
    if not in_nest(ram) or ram[at.MODE] == FINALE:
        return
    top = PLAYFIELD_TOP + BAR_TOP
    write_shadowed(FONT, 8, top, "GRISTMOTHER", (PLUM, INK), 1)
    filled = BAR_WIDTH * ram[at.BOSS_HP] // MAX_HP
    pyxel.rect(BAR_LEFT, top, BAR_WIDTH, 7, UMBER)
    pyxel.rect(BAR_LEFT, top, filled, 7, RED)
    pyxel.line(BAR_LEFT, top, BAR_LEFT + filled - 1, top, ORANGE)
    pyxel.rectb(BAR_LEFT - 1, top - 1, BAR_WIDTH + 2, 9, BONE)
