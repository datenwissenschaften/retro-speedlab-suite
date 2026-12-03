import pyxel

from retrospeedlab.games.counterfall import layout as at
from retrospeedlab.games.counterfall.draw import glow, sprite
from retrospeedlab.games.counterfall.endless_flow import LIVES_LIMIT
from retrospeedlab.games.counterfall.palette import BONE, CYAN, FOG, GOLD, INK, NIGHT, ORANGE, RED, STEEL
from retrospeedlab.games.counterfall.screens import (
    BLINK_EVERY,
    INTRO_CEILING,
    INTRO_FLOOR,
    clear_panel,
    themed_strip,
)
from retrospeedlab.games.counterfall.sheet import FONT
from retrospeedlab.games.counterfall.themes import THEMES
from retrospeedlab.games.counterfall.world_map import level_rooms
from retrospeedlab.games.shared.clock import stopwatch
from retrospeedlab.games.shared.font import write_centered
from retrospeedlab.games.shared.ram import triple, word


def cleared(ram: bytes) -> int:
    return word(ram, at.ENDLESS_CLEARED)


def draw_endless_intro(ram: bytes) -> None:
    theme = THEMES[ram[at.AREA]]
    rooms = level_rooms(ram)
    pyxel.cls(INK)
    themed_strip(theme, INTRO_CEILING - 8, INTRO_CEILING - 1)
    themed_strip(theme, INTRO_FLOOR, INTRO_FLOOR)
    write_centered(FONT, 58, f"ENDLESS LEVEL {cleared(ram) + 1}", (GOLD, NIGHT), 1)
    write_centered(FONT, 80, rooms[0].name, (theme.edge, NIGHT), 2)
    write_centered(FONT, 112, f"{len(rooms)} ROOMS   LIVES {ram[at.ENDLESS_LIVES]}", (FOG, INK), 1)
    sprite("Kit stand", 84, INTRO_CEILING, ram[at.FRAME] // 20 % 2 == 0, True, 0)
    sprite("Ballast", 156, INTRO_FLOOR - 16, False, False, 0)
    write_centered(FONT, 200, f"TIME {stopwatch(triple(ram, at.TIMER))}", (STEEL, INK), 1)
    write_centered(FONT, 212, f"DEATHS {word(ram, at.DEATHS)}", (STEEL, INK), 1)


def draw_endless_clear(ram: bytes) -> None:
    lives = ram[at.ENDLESS_LIVES]
    bonus = " +1" if lives < LIVES_LIMIT else ""
    clear_panel(ram, f"LEVEL {cleared(ram) + 1} CLEAR", f"LIVES {lives}{bonus}")


def draw_over(ram: bytes) -> None:
    frame = ram[at.FRAME]
    pyxel.cls(INK)
    write_centered(FONT, 26, "ENDLESS OVER", (RED, NIGHT), 2)
    write_centered(FONT, 56, "LEVELS CLEARED", (STEEL, INK), 1)
    write_centered(FONT, 72, f"{cleared(ram)}", (GOLD, NIGHT), 2)
    write_centered(FONT, 106, stopwatch(triple(ram, at.TIMER)), (CYAN, NIGHT), 2)
    write_centered(FONT, 132, f"DEATHS {word(ram, at.DEATHS)}   FLIPS {word(ram, at.FLIPS)}", (BONE, INK), 1)
    sprite("Kit fall", 124, 150, frame // 30 % 2 == 1, False, 0)
    glow(128, 158, 12, ORANGE, 0.2)
    if not ram[at.MODE_TIMER] and frame // BLINK_EVERY % 2 == 0:
        write_centered(FONT, 226, "PRESS ENTER", (RED, INK), 1)
