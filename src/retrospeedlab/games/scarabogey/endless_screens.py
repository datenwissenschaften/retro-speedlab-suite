import pyxel

from retrospeedlab.games.scarabogey.draw import scaled_sprite
from retrospeedlab.games.scarabogey.layout import ENDLESS_CLEARED, FRAME, MODE_TIMER, TIMER, TOTAL_STROKES
from retrospeedlab.games.scarabogey.palette import CREAM, GOLD, INK, NIGHT, SKY
from retrospeedlab.games.scarabogey.screens import draw_backdrop
from retrospeedlab.games.scarabogey.sheet import FONT
from retrospeedlab.games.scarabogey.tuning import SCREEN_WIDTH
from retrospeedlab.games.shared.clock import stopwatch
from retrospeedlab.games.shared.font import write_centered
from retrospeedlab.games.shared.ram import Memory, triple, word

BLINK = 30
HEAP_THEME = 6


def draw_endless_over(ram: Memory) -> None:
    frame = ram[FRAME]
    draw_backdrop(HEAP_THEME)
    pyxel.rect(24, 24, SCREEN_WIDTH - 48, 130, NIGHT)
    pyxel.rectb(24, 24, SCREEN_WIDTH - 48, 130, GOLD)
    write_centered(FONT, 34, "ENDLESS RUN OVER", (GOLD, INK), 2)
    write_centered(FONT, 58, "HOLES SUNK", (SKY, INK), 1)
    write_centered(FONT, 70, str(word(ram, ENDLESS_CLEARED)), (CREAM, INK), 2)
    write_centered(FONT, 94, f"STROKES {word(ram, TOTAL_STROKES)}", (SKY, INK), 1)
    write_centered(FONT, 106, f"TIME {stopwatch(triple(ram, TIMER))}", (CREAM, INK), 1)
    scaled_sprite("Portrait", (SCREEN_WIDTH // 2, 134), 1)
    if not ram[MODE_TIMER] and frame // BLINK % 2 == 0:
        write_centered(FONT, 172, "PRESS ENTER", (NIGHT, GOLD), 2)
