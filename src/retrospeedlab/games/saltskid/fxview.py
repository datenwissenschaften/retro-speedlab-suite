import math

import pyxel

from retrospeedlab.games.saltskid.codes import DROPLET, DUST, FLAME, LEVEL_POPUP, OVERTAKE_POPUP, SPRAY
from retrospeedlab.games.saltskid.layout import (
    FRAME,
    PARTICLE_KIND,
    PARTICLE_SIZE,
    PARTICLE_SLOTS,
    PARTICLE_TIMER,
    PARTICLE_X,
    PARTICLE_Y,
    PARTICLES,
    POPUP,
    POPUP_TIMER,
    POPUP_VALUE,
    TRAIL,
    TRAIL_KIND,
    TRAIL_SIZE,
    TRAIL_SLOTS,
    TRAIL_X,
    TRAIL_Y,
    WIND_ANGLE,
    WIND_POWER,
)
from retrospeedlab.games.saltskid.looks import SAIL_COLORS
from retrospeedlab.games.saltskid.palette import CREAM, GOLD, HAZE, INK, OCHRE, ORANGE, RED, SALT, SKY, SLATE
from retrospeedlab.games.saltskid.sheet import FONT
from retrospeedlab.games.saltskid.spray import SAIL_MARK
from retrospeedlab.games.saltskid.tuning import HUD_HEIGHT, PARTICLE_FRAMES, POPUP_FRAMES, SCREEN_WIDTH, VIEW_HEIGHT
from retrospeedlab.games.shared.font import text_width, write_shadowed
from retrospeedlab.games.shared.ram import Memory, word

PARTICLE_COLORS = {
    SPRAY: (SALT, HAZE),
    DUST: (CREAM, OCHRE),
    FLAME: (GOLD, ORANGE),
    DROPLET: (SKY, SALT),
}
STREAKS = 14
STREAK_LENGTH = 10
STREAK_SPEED = 3
PLACES = ("1ST", "2ND", "3RD", "4TH")
POPUP_RISE = 20
POPUP_TOP = 14


def draw_trails(ram: Memory, camera: tuple[int, int]) -> None:
    for slot in range(TRAIL_SLOTS):
        base = TRAIL + slot * TRAIL_SIZE
        kind = ram[base + TRAIL_KIND]
        if not kind:
            continue
        x = word(ram, base + TRAIL_X) - camera[0]
        y = word(ram, base + TRAIL_Y) - camera[1] + HUD_HEIGHT
        pyxel.rect(x - 1, y - 1, 2, 2, GOLD if kind == SAIL_MARK else SLATE)


def draw_particles(ram: Memory, camera: tuple[int, int]) -> None:
    for slot in range(PARTICLE_SLOTS):
        base = PARTICLES + slot * PARTICLE_SIZE
        timer = ram[base + PARTICLE_TIMER]
        if not timer or ram[base + PARTICLE_KIND] not in PARTICLE_COLORS:
            continue
        age = PARTICLE_FRAMES - timer
        spread = (slot % 5 - 2) * age // 4
        x = word(ram, base + PARTICLE_X) - camera[0] + spread
        y = word(ram, base + PARTICLE_Y) - camera[1] + HUD_HEIGHT - age // 3
        fresh, old = PARTICLE_COLORS[ram[base + PARTICLE_KIND]]
        size = 2 if age < PARTICLE_FRAMES // 2 else 1
        pyxel.rect(x, y, size, size, fresh if age < PARTICLE_FRAMES // 2 else old)


def draw_wind(ram: Memory) -> None:
    power = ram[WIND_POWER]
    if not power:
        return
    radians = ram[WIND_ANGLE] * 2 * math.pi / 256
    dx, dy = math.cos(radians), math.sin(radians)
    frame = ram[FRAME]
    for index in range(STREAKS * power // 3):
        travel = (frame * STREAK_SPEED + index * 37) % (SCREEN_WIDTH + VIEW_HEIGHT)
        x = (index * 71 + travel * dx) % SCREEN_WIDTH
        y = HUD_HEIGHT + (index * 53 + travel * dy) % VIEW_HEIGHT
        pyxel.line(x, y, x - dx * STREAK_LENGTH, y - dy * STREAK_LENGTH, SALT)


def popup_text(ram: Memory) -> tuple[str, int]:
    if ram[POPUP] == LEVEL_POPUP:
        return f"SAIL {ram[POPUP_VALUE]}", SAIL_COLORS[min(3, ram[POPUP_VALUE])]
    if ram[POPUP] == OVERTAKE_POPUP:
        return f"UP TO {PLACES[min(3, ram[POPUP_VALUE])]}", GOLD
    return "", RED


def draw_popup(ram: Memory, x: int, y: int) -> None:
    timer = ram[POPUP_TIMER]
    text, color = popup_text(ram)
    if not timer or not text:
        return
    rise = (POPUP_FRAMES - timer) * POPUP_RISE // POPUP_FRAMES
    left = max(2, min(SCREEN_WIDTH - 2 - text_width(text, 1), x - text_width(text, 1) // 2))
    write_shadowed(FONT, left, max(HUD_HEIGHT + 2, y - POPUP_TOP - rise), text, (color, INK), 1)
