import pyxel

from retrospeedlab.games.hushbeat import layout as at
from retrospeedlab.games.hushbeat.draw import cell_origin, faded, solid, sprite
from retrospeedlab.games.hushbeat.heists import HEISTS
from retrospeedlab.games.hushbeat.palette import BONE, GOLD, INK, NIGHT, ORANGE, PINK, RED
from retrospeedlab.games.hushbeat.sheet import FONT
from retrospeedlab.games.hushbeat.stage import heist_rooms, in_endless
from retrospeedlab.games.hushbeat.tuning import (
    BEATS_PER_BAR,
    COLUMNS,
    PLAYFIELD_HEIGHT,
    PLAYFIELD_TOP,
    SCREEN_WIDTH,
    TILE,
)
from retrospeedlab.games.shared.clock import stopwatch
from retrospeedlab.games.shared.font import write_centered, write_shadowed
from retrospeedlab.games.shared.ram import Memory, triple, word

MAESTRO_X = 7 * TILE
BATON_SWING = 10
FLASH_EVERY = 6
BORDER = 4
COUNT_LIFT = 18
COUNT_LOW_CELL = 2 * COLUMNS


def draw_count_in(ram: Memory) -> None:
    left = BEATS_PER_BAR - ram[at.BAR_BEAT]
    x, y = cell_origin(ram[at.HERO_CELL])
    pulse = ram[at.BEAT_PHASE] < BEATS_PER_BAR
    pyxel.circb(x + 8, y + 8, 12 + (2 if pulse else 0), GOLD if pulse else ORANGE)
    top = y - COUNT_LIFT if ram[at.HERO_CELL] >= COUNT_LOW_CELL else y + COUNT_LIFT
    write_shadowed(FONT, x + 3, top, f"{left}", (BONE if pulse else ORANGE, PINK), 2)


def draw_caught(ram: Memory) -> None:
    flashing = ram[at.MODE_TIMER] // FLASH_EVERY % 2 == 0
    color = RED if flashing else ORANGE
    for inset in range(BORDER):
        pyxel.rectb(inset, PLAYFIELD_TOP + inset, SCREEN_WIDTH - 2 * inset, PLAYFIELD_HEIGHT - 2 * inset, color)
    x, y = cell_origin(ram[at.CATCHER])
    pyxel.rect(x + 5, y - 14, 6, 11, BONE)
    pyxel.rectb(x + 5, y - 14, 6, 11, INK)
    pyxel.line(x + 8, y - 12, x + 8, y - 7, RED)
    pyxel.pset(x + 8, y - 5, RED)
    middle = PLAYFIELD_TOP + PLAYFIELD_HEIGHT // 2
    faded(0.6)
    pyxel.rect(0, middle - 14, SCREEN_WIDTH, 28, INK)
    solid()
    write_centered(FONT, middle - 7, "BUSTED!", (color, INK), 2)


def heist_title(ram: Memory) -> str:
    if in_endless(ram):
        return f"LEVEL {word(ram, at.CLEARED) + 1}"
    return HEISTS[ram[at.HEIST]].name


def draw_heist_clear(ram: Memory) -> None:
    heist = ram[at.HEIST]
    top = PLAYFIELD_TOP + 52
    faded(0.8)
    pyxel.rect(0, top - 16, SCREEN_WIDTH, 84, INK)
    solid()
    write_centered(FONT, top - 8, heist_title(ram), (GOLD, NIGHT), 2)
    write_centered(FONT, top + 8, "CRACKED!", (BONE, PINK), 2)
    total = sum(len(room.loot) for room in heist_rooms(ram))
    split = triple(ram, at.HEIST_SPLITS + heist * at.SPLIT_SIZE)
    write_centered(FONT, top + 30, f"SPLIT {stopwatch(split)}", (BONE, INK), 1)
    write_centered(FONT, top + 42, f"LOOT {ram[at.HEIST_LOOT + heist]}/{total}", (GOLD, INK), 1)
    write_centered(FONT, top + 54, f"BUSTS {ram[at.HEIST_BUSTS + heist]}", (RED, INK), 1)


def draw_maestro(ram: Memory, angry: bool) -> None:
    sprite("Maestro angry" if angry else "Maestro", MAESTRO_X, PLAYFIELD_TOP, False)
    swing = BATON_SWING if ram[at.BAR_BEAT] % 2 else -BATON_SWING
    lift = 3 if ram[at.BEAT_PHASE] < BEATS_PER_BAR else 0
    sprite("Baton", MAESTRO_X + 12 + swing, PLAYFIELD_TOP + 12 - lift, swing < 0)
