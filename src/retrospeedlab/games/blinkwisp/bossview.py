import pyxel

from retrospeedlab.games.blinkwisp import layout as at
from retrospeedlab.games.blinkwisp.boss import boss_center
from retrospeedlab.games.blinkwisp.codes import DEFEAT
from retrospeedlab.games.blinkwisp.draw import glow, recolor, scaled_sprite, sprite
from retrospeedlab.games.blinkwisp.gloam import FEED, MAX_HP
from retrospeedlab.games.blinkwisp.palette import BONE, BROWN, GOLD, INK, ORANGE, PLUM, RED, ROSE
from retrospeedlab.games.blinkwisp.sheet import FONT
from retrospeedlab.games.blinkwisp.tuning import DEFEAT_FRAMES
from retrospeedlab.games.shared.font import write_shadowed

FEEDING = ((BROWN, ORANGE), (BONE, GOLD), (PLUM, RED))
FLASH = tuple((color, BONE) for color in range(16))
FLAP_FRAMES = 6
HALF_SPRITE_WIDTH, SPRITE_RISE = 16, 11
BAR_WIDTH = 120
BAR_LEFT = 76


def boss_look(ram: bytes, frame: int) -> str:
    if ram[at.BOSS_MODE] == FEED:
        return "Gloam Moth closed"
    return "Gloam Moth open" if frame // FLAP_FRAMES % 2 else "Gloam Moth closed"


def draw_boss(ram: bytes, top: int, frame: int) -> None:
    x, y = boss_center(ram)
    left, upper = x - HALF_SPRITE_WIDTH, top + y - SPRITE_RISE
    if ram[at.MODE] == DEFEAT:
        recolor(FLASH if frame // 2 % 2 else ())
        scaled_sprite("Gloam Moth open", left, upper, max(0.1, ram[at.MODE_TIMER] / DEFEAT_FRAMES), 0)
        pyxel.pal()
        return
    pyxel.dither(0.5)
    pyxel.elli(x - 10, top + y + 14, 20, 5, INK)
    pyxel.dither(1.0)
    feeding = ram[at.BOSS_MODE] == FEED
    if feeding:
        glow(x, top + y, 22, ORANGE, 0.3)
    flash = ram[at.BOSS_INVULNERABLE] and frame // 2 % 2
    recolor(FLASH if flash else FEEDING if feeding else ())
    sprite(boss_look(ram, frame), left, upper, False)
    pyxel.pal()


def draw_boss_bar(ram: bytes, top: int) -> None:
    pyxel.rect(0, top, BAR_LEFT + BAR_WIDTH + 6, 15, INK)
    write_shadowed(FONT, 8, top + 4, "GLOAM MOTH", (ROSE, INK), 1)
    pyxel.rect(BAR_LEFT, top + 4, BAR_WIDTH + 2, 7, INK)
    pyxel.rectb(BAR_LEFT, top + 4, BAR_WIDTH + 2, 7, BONE)
    pyxel.rect(BAR_LEFT + 1, top + 5, BAR_WIDTH * ram[at.BOSS_HP] // MAX_HP, 5, RED)
