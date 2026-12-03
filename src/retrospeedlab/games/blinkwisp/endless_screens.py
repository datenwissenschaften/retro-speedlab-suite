import pyxel

from retrospeedlab.games.blinkwisp import layout as at
from retrospeedlab.games.blinkwisp.draw import sprite
from retrospeedlab.games.blinkwisp.endless_run import cleared
from retrospeedlab.games.blinkwisp.grid import current_room
from retrospeedlab.games.blinkwisp.palette import BONE, CYAN, DEEP, DUSK, GOLD, INK, MIST, ROSE, STONE
from retrospeedlab.games.blinkwisp.sheet import FONT
from retrospeedlab.games.blinkwisp.tuning import PLAYFIELD_TOP, SCREEN_WIDTH
from retrospeedlab.games.shared.clock import stopwatch
from retrospeedlab.games.shared.font import write_centered
from retrospeedlab.games.shared.ram import triple

BLINK_EVERY = 32


def counted(count: int, noun: str) -> str:
    return f"{count} {noun}{'' if count == 1 else 'S'}"


def draw_endless_intro(ram: bytes) -> None:
    room = current_room(ram)
    frame = ram[at.FRAME]
    pyxel.cls(INK)
    write_centered(FONT, 60, "ENDLESS", (GOLD, DUSK), 2)
    write_centered(FONT, 88, f"LEVEL {cleared(ram) + 1}", (CYAN, DEEP), 2)
    fixtures = f"{counted(len(room.braziers), 'BRAZIER')}   {counted(len(room.moths), 'MOTH')}"
    write_centered(FONT, 122, fixtures, (MIST, INK), 1)
    write_centered(FONT, 136, f"LIVES {ram[at.ENDLESS_LIVES]}", (ROSE, INK), 1)
    sprite(f"Wisp {frame // 4 % 3 + 1}", 124, 156 + (frame // 8 % 2), False)
    write_centered(FONT, 210, f"TIME {stopwatch(triple(ram, at.TIMER))}", (STONE, INK), 1)


def draw_endless_clear(ram: bytes) -> None:
    top = PLAYFIELD_TOP + 70
    pyxel.dither(0.7)
    pyxel.rect(0, top - 10, SCREEN_WIDTH, 64, INK)
    pyxel.dither(1.0)
    write_centered(FONT, top, f"LEVEL {cleared(ram) + 1} CLEAR!", (GOLD, INK), 2)
    write_centered(FONT, top + 24, f"SCORE {triple(ram, at.SCORE):07d}", (BONE, INK), 1)
    write_centered(FONT, top + 36, f"BEST CHAIN x{ram[at.BEST_CHAIN]}", (ROSE, INK), 1)


def draw_endless_over(ram: bytes) -> None:
    frame = ram[at.FRAME]
    pyxel.cls(INK)
    write_centered(FONT, 30, "THE WISP GOES DARK", (GOLD, DUSK), 2)
    write_centered(FONT, 62, "ENDLESS - LEVELS CLEARED", (MIST, INK), 1)
    write_centered(FONT, 76, str(cleared(ram)), (CYAN, DEEP), 2)
    write_centered(FONT, 104, f"SCORE {triple(ram, at.SCORE):07d}", (BONE, INK), 1)
    totals = f"BEST CHAIN x{ram[at.BEST_CHAIN]}   TIME {stopwatch(triple(ram, at.TIMER))}"
    write_centered(FONT, 116, totals, (ROSE, INK), 1)
    sprite("Nell hurt", 120, 136, False)
    sprite(f"Wisp {frame // 4 % 3 + 1}", 126, 128 - (frame // 10 % 2), False)
    if not ram[at.MODE_TIMER] and frame // BLINK_EVERY % 2 == 0:
        write_centered(FONT, 166, "PRESS ENTER", (BONE, INK), 1)
