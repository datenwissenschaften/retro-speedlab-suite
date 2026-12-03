import pyxel

from retrospeedlab.games.deepset import layout as at
from retrospeedlab.games.deepset.draw import glow, sprite
from retrospeedlab.games.deepset.endless import cleared
from retrospeedlab.games.deepset.palette import ASH, BONE, GOLD, INK, NIGHT, RED, STONE
from retrospeedlab.games.deepset.screens import BLINK_EVERY, shaft_walls
from retrospeedlab.games.deepset.sheet import FONT
from retrospeedlab.games.deepset.themes import THEMES
from retrospeedlab.games.deepset.tuning import SCREEN_HEIGHT, SCREEN_WIDTH
from retrospeedlab.games.shared.clock import stopwatch
from retrospeedlab.games.shared.font import write_centered
from retrospeedlab.games.shared.ram import triple, word

HEADLINE_Y = 34
CLEARED_LABEL_Y = 62
CLEARED_Y = 74
TIME_Y = 100
STATS_Y = 114
TAM_Y = 134
PROMPT_Y = 162
TAM_SWAY = 40


def draw_endless_over(ram: bytes) -> None:
    frame = ram[at.FRAME]
    pyxel.cls(INK)
    shaft_walls(THEMES[ram[at.DEPTH]], 0, SCREEN_HEIGHT)
    write_lines(ram)
    glow(SCREEN_WIDTH // 2, TAM_Y + 6, 12, RED, 0.2)
    sprite("Tam hurt", SCREEN_WIDTH // 2 - 4, TAM_Y, frame // TAM_SWAY % 2 == 1)
    if not ram[at.MODE_TIMER] and frame // BLINK_EVERY % 2 == 0:
        write_centered(FONT, PROMPT_Y, "PRESS START", (BONE, STONE), 1)


def write_lines(ram: bytes) -> None:
    write_centered(FONT, HEADLINE_Y, "ENDLESS OVER", (RED, NIGHT), 2)
    write_centered(FONT, CLEARED_LABEL_Y, "LEVELS CLEARED", (ASH, INK), 1)
    write_centered(FONT, CLEARED_Y, f"{cleared(ram)}", (GOLD, NIGHT), 2)
    write_centered(FONT, TIME_Y, f"TIME {stopwatch(triple(ram, at.TIMER))}", (BONE, INK), 1)
    stats = f"FOES {word(ram, at.KILLS)}  SET {word(ram, at.PAVES)}  BEST COMBO {ram[at.BEST_COMBO]}"
    write_centered(FONT, STATS_Y, stats, (STONE, INK), 1)
