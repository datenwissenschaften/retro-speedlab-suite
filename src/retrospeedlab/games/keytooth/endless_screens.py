import pyxel

from retrospeedlab.games.keytooth import layout as at
from retrospeedlab.games.keytooth.codes import LOCKED
from retrospeedlab.games.keytooth.draw import sprite
from retrospeedlab.games.keytooth.endless_run import floors_cleared
from retrospeedlab.games.keytooth.palette import BONE, DUSK, GOLD, INK, MIST, RED, ROSE, STONE
from retrospeedlab.games.keytooth.screens import BLINK_EVERY, FLOOR_TOP, draw_floor_band, draw_teeth_line
from retrospeedlab.games.keytooth.sheet import FONT
from retrospeedlab.games.keytooth.stage import floor_plan
from retrospeedlab.games.keytooth.themes import THEMES
from retrospeedlab.games.shared.clock import stopwatch
from retrospeedlab.games.shared.font import write_centered
from retrospeedlab.games.shared.ram import Memory, triple, word


def draw_endless_intro(ram: Memory) -> None:
    plan = floor_plan(ram)
    rooms = sum(room is not None for room in plan.rooms)
    locks = sum(kind == LOCKED for kind in plan.doors)
    pyxel.cls(INK)
    draw_floor_band(plan.theme, FLOOR_TOP)
    write_centered(FONT, 40, "ENDLESS MODE", (GOLD, DUSK), 1)
    write_centered(FONT, 56, f"FLOOR {floors_cleared(ram) + 1}", (BONE, DUSK), 2)
    write_centered(FONT, 82, plan.name, (THEMES[plan.theme].accent, INK), 2)
    doors = "LOCKED DOOR" if locks == 1 else "LOCKED DOORS"
    write_centered(FONT, 110, f"{rooms} ROOMS  {locks} {doors}", (MIST, INK), 1)
    write_centered(FONT, 122, "EACH FLOOR CLEARED GROWS TWO TEETH", (ROSE, INK), 1)
    draw_teeth_line(ram, 136)
    write_centered(FONT, 152, f"TIME {stopwatch(triple(ram, at.TIMER))}", (STONE, INK), 1)


def draw_endless_over(ram: Memory) -> None:
    pyxel.cls(INK)
    write_centered(FONT, 40, "SHATTERED", (RED, INK), 2)
    write_centered(FONT, 70, "FLOORS CLEARED", (MIST, INK), 1)
    write_centered(FONT, 82, f"{floors_cleared(ram)}", (GOLD, DUSK), 2)
    write_centered(FONT, 108, f"FOES {word(ram, at.KILLS)}   DOORS {ram[at.DOORS]}", (ROSE, INK), 1)
    write_centered(FONT, 120, f"TIME {stopwatch(triple(ram, at.TIMER))}", (BONE, INK), 1)
    for index, (dx, dy) in enumerate(((-14, 0), (-4, -6), (6, 2), (14, -4), (0, 8))):
        sprite("Tooth", 124 + dx, 150 + dy + index % 2, False)
    if not ram[at.MODE_TIMER] and ram[at.FRAME] // BLINK_EVERY % 2 == 0:
        write_centered(FONT, 190, "PRESS ENTER", (BONE, INK), 1)
