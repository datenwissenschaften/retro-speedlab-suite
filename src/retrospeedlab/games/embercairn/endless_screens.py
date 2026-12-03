import pyxel

from retrospeedlab.games.embercairn import layout as at
from retrospeedlab.games.embercairn.draw import sprite
from retrospeedlab.games.embercairn.endless_run import quotas_banked
from retrospeedlab.games.embercairn.palette import BLOOD, BONE, DUSK, FLAME, INK, MIST, PLUM, SLATE
from retrospeedlab.games.embercairn.screens import BLINK_EVERY, draw_band, goal_line
from retrospeedlab.games.embercairn.sheet import FONT
from retrospeedlab.games.embercairn.stage import night_plan
from retrospeedlab.games.embercairn.themes import THEMES
from retrospeedlab.games.shared.clock import stopwatch
from retrospeedlab.games.shared.font import write_centered
from retrospeedlab.games.shared.ram import Memory, triple, word

EMBER_PILE = ((-14, 0), (-4, -6), (6, 2), (14, -4), (0, 8))


def draw_endless_intro(ram: Memory) -> None:
    plan = night_plan(ram)
    pyxel.cls(INK)
    draw_band(plan.theme)
    write_centered(FONT, 40, "ENDLESS MODE", (FLAME, DUSK), 1)
    write_centered(FONT, 56, "ONE LONG NIGHT", (BONE, DUSK), 2)
    write_centered(FONT, 82, plan.name, (THEMES[plan.theme].accent, INK), 2)
    write_centered(FONT, 108, goal_line(plan), (MIST, INK), 1)
    write_centered(FONT, 122, plan.hint, (PLUM, INK), 1)
    write_centered(FONT, 146, f"TIME {stopwatch(triple(ram, at.TIMER))}", (SLATE, INK), 1)


def draw_endless_over(ram: Memory) -> None:
    pyxel.cls(INK)
    write_centered(FONT, 40, "SNUFFED OUT", (BLOOD, INK), 2)
    write_centered(FONT, 70, "QUOTAS BANKED", (MIST, INK), 1)
    write_centered(FONT, 82, f"{quotas_banked(ram)}", (FLAME, DUSK), 2)
    write_centered(FONT, 108, f"EMBERS {word(ram, at.TOTAL)}   FOES {word(ram, at.KILLS)}", (BONE, INK), 1)
    write_centered(FONT, 120, f"TIME {stopwatch(triple(ram, at.TIMER))}", (BONE, INK), 1)
    for index, (dx, dy) in enumerate(EMBER_PILE):
        sprite("Ember", 124 + dx, 150 + dy + index % 2, False)
    if not ram[at.MODE_TIMER] and ram[at.FRAME] // BLINK_EVERY % 2 == 0:
        write_centered(FONT, 190, "PRESS ENTER", (BONE, INK), 1)
