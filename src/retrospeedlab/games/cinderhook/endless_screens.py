import pyxel

from retrospeedlab.games.cinderhook import layout as at
from retrospeedlab.games.cinderhook.backdrop import draw_sky
from retrospeedlab.games.cinderhook.draw import glow, sprite
from retrospeedlab.games.cinderhook.palette import BARK, BONE, DUSK, FOG, GOLD, INK, NIGHT, RED, SLATE
from retrospeedlab.games.cinderhook.sheet import FONT
from retrospeedlab.games.cinderhook.themes import THEMES
from retrospeedlab.games.cinderhook.tuning import PLAYFIELD_TOP, SCREEN_WIDTH, VIEW_HEIGHT
from retrospeedlab.games.shared.clock import stopwatch
from retrospeedlab.games.shared.font import write_centered
from retrospeedlab.games.shared.ram import triple, word

BLINK_EVERY = 32
SMOKE_PUFFS = 6
GROUND_Y = 168
CENTER = SCREEN_WIDTH // 2
SCREEN_HEIGHT = PLAYFIELD_TOP + VIEW_HEIGHT


def smoke(frame: int) -> None:
    for puff in range(SMOKE_PUFFS):
        rise = (frame + puff * 20) % 120
        pyxel.circ(CENTER + (puff % 3 - 1) * 4 + rise // 12, GROUND_Y - 16 - rise // 5, 1 + rise // 40, SLATE)


def draw_over(ram: bytes) -> None:
    frame = ram[at.FRAME]
    pyxel.cls(INK)
    draw_sky(THEMES[ram[at.STAGE]], frame)
    pyxel.dither(0.75)
    pyxel.rect(0, 12, SCREEN_WIDTH, 120, INK)
    pyxel.dither(1.0)
    write_centered(FONT, 20, "THE FUSE IS OUT", (RED, NIGHT), 2)
    write_centered(FONT, 44, "ENDLESS RUN OVER", (GOLD, INK), 1)
    write_centered(FONT, 66, "LEVELS CLEARED", (FOG, INK), 1)
    write_centered(FONT, 78, f"{word(ram, at.ENDLESS_CLEARED)}", (BONE, DUSK), 2)
    write_centered(FONT, 102, f"TIME {stopwatch(triple(ram, at.TIMER))}", (BONE, INK), 1)
    hooks, chain = word(ram, at.HOOKS), ram[at.BEST_CHAIN]
    write_centered(FONT, 116, f"DEATHS {word(ram, at.DEATHS)}   HOOKS {hooks}   BEST CHAIN x{chain}", (FOG, INK), 1)
    pyxel.rect(0, GROUND_Y, SCREEN_WIDTH, SCREEN_HEIGHT - GROUND_Y, NIGHT)
    pyxel.line(0, GROUND_Y, SCREEN_WIDTH, GROUND_Y, BARK)
    glow(CENTER, GROUND_Y - 6, 10, RED, 0.25)
    smoke(frame)
    sprite("Flick stand", CENTER - 5, GROUND_Y - 16, False)
    if not ram[at.MODE_TIMER] and frame // BLINK_EVERY % 2 == 0:
        write_centered(FONT, 196, "ENTER FOR THE TITLE", (BONE, RED), 1)
