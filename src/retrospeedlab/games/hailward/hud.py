import pyxel

from retrospeedlab.games.hailward import layout as at
from retrospeedlab.games.hailward.crown import PHASE_WORTH, crown_damage
from retrospeedlab.games.hailward.draw import label, sprite
from retrospeedlab.games.hailward.palette import AMBER, FOAM, GULL, ICE, INK, LAMP, SLATE, STORM
from retrospeedlab.games.hailward.sheet import FONT
from retrospeedlab.games.hailward.stage import cleared, current_wave, in_endless
from retrospeedlab.games.hailward.tuning import CHARGE_FULL, CROWN_PHASES, HEART_HP, HUD_HEIGHT, SCREEN_WIDTH
from retrospeedlab.games.hailward.village import WINDOWS
from retrospeedlab.games.shared.clock import stopwatch
from retrospeedlab.games.shared.font import text_width, write
from retrospeedlab.games.shared.ram import Memory, triple

TEXT_Y = 4
LIGHTS_Y = 3
LEFT = 4
LIGHTS_X = 102
LIGHT_STEP = 6
BOATS_X = 154
BAR_WIDTH = 44
RIGHT = SCREEN_WIDTH - 4
CROWN_TOTAL = PHASE_WORTH * CROWN_PHASES + HEART_HP


def draw_heading(ram: Memory) -> None:
    if in_endless(ram):
        write(FONT, LEFT, TEXT_Y, f"SQUALL {cleared(ram) + 1}", ICE, 1)
        return
    write(FONT, LEFT, TEXT_Y, str(ram[at.WAVE] + 1), AMBER, 1)
    write(FONT, LEFT + 9, TEXT_Y, current_wave(ram).name, FOAM, 1)


def draw_lights(ram: Memory) -> None:
    for index in range(len(WINDOWS)):
        lit = ram[at.LIGHT_MASK] >> index & 1
        sprite("Window lit" if lit else "Window dark", LIGHTS_X + index * LIGHT_STEP, LIGHTS_Y)


def draw_boats(ram: Memory) -> None:
    quota = current_wave(ram).fleet.quota
    sprite("Boat icon", BOATS_X, TEXT_Y - 1)
    write(FONT, BOATS_X + 10, TEXT_Y, f"{ram[at.HOME]}/{quota}", LAMP if ram[at.HOME] else GULL, 1)


def draw_crown_bar(ram: Memory) -> None:
    left = CROWN_TOTAL - crown_damage(ram)
    pyxel.rect(BOATS_X, TEXT_Y + 1, BAR_WIDTH, 5, INK)
    pyxel.rect(BOATS_X, TEXT_Y + 1, BAR_WIDTH * left // CROWN_TOTAL, 5, ICE)
    pyxel.rectb(BOATS_X - 1, TEXT_Y, BAR_WIDTH + 2, 7, SLATE)


def draw_charge(ram: Memory) -> None:
    full = ram[at.CHARGE] >= CHARGE_FULL
    pyxel.rect(0, HUD_HEIGHT - 2, SCREEN_WIDTH, 2, STORM)
    color = LAMP if full and ram[at.FRAME] // 6 % 2 else AMBER
    pyxel.rect(0, HUD_HEIGHT - 2, SCREEN_WIDTH * ram[at.CHARGE] // CHARGE_FULL, 2, color)


def draw_hud(ram: Memory) -> None:
    pyxel.rect(0, 0, SCREEN_WIDTH, HUD_HEIGHT, INK)
    draw_heading(ram)
    draw_lights(ram)
    if current_wave(ram).piece.crown:
        draw_crown_bar(ram)
    else:
        draw_boats(ram)
    clock = stopwatch(triple(ram, at.TIMER))
    label(RIGHT - text_width(clock, 1), TEXT_Y, clock, FOAM, 1)
    draw_charge(ram)
