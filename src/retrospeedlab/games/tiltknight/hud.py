import pyxel

from retrospeedlab.games.shared.clock import stopwatch
from retrospeedlab.games.shared.ram import Memory, triple
from retrospeedlab.games.tiltknight import layout as at
from retrospeedlab.games.tiltknight.draw import centered, curled_tatu, label, sprite
from retrospeedlab.games.tiltknight.palette import GOLD, GREEN, INK, MINT, MIST, NIGHT, ORANGE, RED, SLATE, STONE, WHITE
from retrospeedlab.games.tiltknight.stage import (
    at_belfry,
    cleared,
    current_playfield,
    floor_index,
    floor_name,
    in_endless,
)
from retrospeedlab.games.tiltknight.tables import TABLES
from retrospeedlab.games.tiltknight.targets import lit_count
from retrospeedlab.games.tiltknight.tuning import ENDLESS_BALLS, FIELD_LEFT, FIELD_RIGHT, SCREEN_WIDTH, TILT_LIMIT

HUD_HEIGHT = 16
TEXT_Y = 5
PANEL_CENTER_LEFT = FIELD_LEFT // 2
PANEL_CENTER_RIGHT = (FIELD_RIGHT + SCREEN_WIDTH) // 2
STOREY_TOP, STOREY_HEIGHT, STOREY_GAP = 40, 22, 3
STOREY_LEFT, STOREY_WIDTH = 8, 28
METER_TOP, METER_HEIGHT, METER_WIDTH = 50, 90, 10
BLINK = 8
SHIELD_STEP = 7
BALL_STEP = 9


def draw_tower(ram: Memory) -> None:
    centered(PANEL_CENTER_LEFT, 24, "TOWER", MIST, 1)
    floors = len(TABLES)
    for storey in range(floors):
        y = STOREY_TOP + (floors - 1 - storey) * (STOREY_HEIGHT + STOREY_GAP)
        climbed = storey < ram[at.TOP_FLOOR]
        here = storey == floor_index(ram)
        pyxel.rect(STOREY_LEFT, y, STOREY_WIDTH, STOREY_HEIGHT, GREEN if climbed else SLATE)
        pyxel.rectb(STOREY_LEFT, y, STOREY_WIDTH, STOREY_HEIGHT, GOLD if here else STONE)
        label(STOREY_LEFT + 3, y + 3, str(storey + 1), WHITE if here else MIST, 1)
        if here:
            curled_tatu(STOREY_LEFT + 19, y + 11, ram[at.FRAME] // BLINK)


def draw_endless_panel(ram: Memory) -> None:
    centered(PANEL_CENTER_LEFT, 24, "FLOOR", MIST, 1)
    centered(PANEL_CENTER_LEFT, 36, str(cleared(ram) + 1), GOLD, 2)
    centered(PANEL_CENTER_LEFT, 60, "BALLS", MIST, 1)
    for index in range(ENDLESS_BALLS):
        x = PANEL_CENTER_LEFT - ENDLESS_BALLS * BALL_STEP // 2 + index * BALL_STEP + 1
        if index < ram[at.BALLS]:
            curled_tatu(x + 3, 75, 0)
        else:
            pyxel.rect(x + 2, 74, 3, 3, STONE)


def draw_tilt(ram: Memory) -> None:
    locked = ram[at.TILT_LOCK] > 0
    blink = ram[at.FRAME] // BLINK % 2
    centered(PANEL_CENTER_RIGHT, 24, "TILT", RED if locked and blink else MIST, 1)
    left = PANEL_CENTER_RIGHT - METER_WIDTH // 2
    pyxel.rect(left, METER_TOP, METER_WIDTH, METER_HEIGHT, NIGHT)
    filled = METER_HEIGHT if locked else ram[at.TILT] * METER_HEIGHT // TILT_LIMIT
    color = RED if locked or ram[at.TILT] * 3 > TILT_LIMIT * 2 else ORANGE if ram[at.TILT] * 3 > TILT_LIMIT else MINT
    pyxel.rect(left, METER_TOP + METER_HEIGHT - filled, METER_WIDTH, filled, color)
    pyxel.rectb(left - 1, METER_TOP - 1, METER_WIDTH + 2, METER_HEIGHT + 2, STONE)


def draw_shields(ram: Memory) -> None:
    if at_belfry(ram):
        label(SCREEN_WIDTH - 52, TEXT_Y, "BELL", GOLD, 1)
        label(SCREEN_WIDTH - 22, TEXT_Y, str(ram[at.BELL_HP]), WHITE, 1)
        return
    total = current_playfield(ram).targets
    for index in range(total):
        name = "Lit shield" if index < lit_count(ram) else "Dark shield"
        sprite(name, SCREEN_WIDTH - 6 - (total - index) * SHIELD_STEP, TEXT_Y)


def draw_hud(ram: Memory) -> None:
    pyxel.rect(0, 0, SCREEN_WIDTH, HUD_HEIGHT, INK)
    pyxel.line(0, HUD_HEIGHT, SCREEN_WIDTH - 1, HUD_HEIGHT, SLATE)
    number = cleared(ram) + 1 if in_endless(ram) else floor_index(ram) + 1
    label(5, TEXT_Y, f"{number}F", GOLD, 1)
    label(26, TEXT_Y, "ENDLESS" if in_endless(ram) else floor_name(ram), MIST, 1)
    centered(FIELD_RIGHT - 70, TEXT_Y, stopwatch(triple(ram, at.TIMER)), WHITE, 1)
    draw_shields(ram)
    if in_endless(ram):
        draw_endless_panel(ram)
    else:
        draw_tower(ram)
    draw_tilt(ram)
