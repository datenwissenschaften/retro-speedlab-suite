import pyxel

from retrospeedlab.games.shared.font import write_centered
from retrospeedlab.games.shared.ram import triple
from retrospeedlab.games.zenith_rush import layout as at
from retrospeedlab.games.zenith_rush.course import cleared
from retrospeedlab.games.zenith_rush.palette import CRIMSON, CYAN, NAVY, VOID, WHITE, YELLOW
from retrospeedlab.games.zenith_rush.sheet import FONT

BLINK_PERIOD, BLINK_ON = 40, 28
SHADOW = (WHITE, NAVY)


def draw_endless_over(ram: bytes) -> None:
    pyxel.cls(VOID)
    write_centered(FONT, 64, "ENDLESS", (CYAN, NAVY), 1)
    write_centered(FONT, 78, "GAME OVER", (CRIMSON, NAVY), 2)
    write_centered(FONT, 106, "LEVELS CLEARED", SHADOW, 1)
    write_centered(FONT, 118, f"{cleared(ram)}", (YELLOW, CRIMSON), 2)
    write_centered(FONT, 144, f"SCORE {triple(ram, at.SCORE):07d}", SHADOW, 1)
    if not ram[at.MODE_TIMER] and ram[at.FRAME] % BLINK_PERIOD < BLINK_ON:
        write_centered(FONT, 164, "PRESS ENTER", SHADOW, 1)
