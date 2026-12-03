import pyxel

from retrospeedlab.games.saltskid.draw import sprite
from retrospeedlab.games.saltskid.layout import ENDLESS_CLEARED, FRAME, MODE_TIMER, OVERTAKES, SAILS_FIRED, TIMER
from retrospeedlab.games.saltskid.palette import DUSK, GOLD, HAZE, INK, NIGHT, SALT, SKY
from retrospeedlab.games.saltskid.sheet import FONT
from retrospeedlab.games.saltskid.title import draw_flat, draw_sky
from retrospeedlab.games.saltskid.tuning import SCREEN_WIDTH
from retrospeedlab.games.shared.clock import stopwatch
from retrospeedlab.games.shared.font import write_centered
from retrospeedlab.games.shared.ram import Memory, triple, word

BLINK = 30


def draw_endless_over(ram: Memory) -> None:
    frame = ram[FRAME]
    draw_sky()
    draw_flat(frame)
    pyxel.rect(24, 30, SCREEN_WIDTH - 48, 118, NIGHT)
    pyxel.rectb(24, 30, SCREEN_WIDTH - 48, 118, DUSK)
    write_centered(FONT, 40, "ENDLESS RUN OVER", (GOLD, INK), 2)
    write_centered(FONT, 64, "RACES WON", (HAZE, INK), 1)
    write_centered(FONT, 76, str(word(ram, ENDLESS_CLEARED)), (SALT, INK), 2)
    write_centered(FONT, 100, f"SAILS {word(ram, SAILS_FIRED)}  OVERTAKES {word(ram, OVERTAKES)}", (SKY, INK), 1)
    write_centered(FONT, 114, f"TIME {stopwatch(triple(ram, TIMER))}", (SALT, INK), 1)
    sprite("Pell", SCREEN_WIDTH // 2 - 8, 128)
    if not ram[MODE_TIMER] and frame // BLINK % 2 == 0:
        write_centered(FONT, 170, "PRESS ENTER", (NIGHT, GOLD), 2)
