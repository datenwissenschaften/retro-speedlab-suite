from math import sqrt

from retrospeedlab.games.cinderhook.anchors import sway
from retrospeedlab.games.cinderhook.codes import (
    BOSS_HIT,
    BOUNCE,
    FINALE,
    POP_SLOW,
    POP_SMASH,
    SPLASH,
    STEAM,
)
from retrospeedlab.games.cinderhook.drops import clear_drops, spit
from retrospeedlab.games.cinderhook.effects import burst, popup, shake, signal
from retrospeedlab.games.cinderhook.hazards import Box, hero_box, overlaps
from retrospeedlab.games.cinderhook.layout import (
    BOSS_CLOCK,
    BOSS_FLASH,
    BOSS_HP,
    BOSS_SLOW,
    BOSS_SPIT,
    BOSS_X,
    BOSS_Y,
    MODE,
    MODE_TIMER,
)
from retrospeedlab.games.cinderhook.motion import hero_pixel, set_velocity, velocity
from retrospeedlab.games.cinderhook.rope import let_go
from retrospeedlab.games.cinderhook.tuning import FINALE_FRAMES
from retrospeedlab.games.shared.ram import Memory, set_word, word

MAX_HP = 9
HOME_X, HOME_Y = 128, 116
ROAM_X, ROAM_Y = 76, 14
ROAM_PERIOD, BOB_PERIOD = 420, 150
HALF_WIDTH, HALF_HEIGHT = 20, 15
HIT_SPEED = 56
HIT_FLASH = 54
SLOW_FRAMES = 30
BOUNCE_SPEED = 52
SPIT_EVERY = (70, 64, 58, 52, 46, 41, 36, 32, 28)
SPIT_SPREAD = (1, 1, 1, 2, 2, 2, 3, 3, 3)
CLOCK_LIMIT = 0xFFFF


def boss_center(ram: Memory) -> tuple[int, int]:
    return word(ram, BOSS_X), word(ram, BOSS_Y)


def boss_box(ram: Memory) -> Box:
    x, y = boss_center(ram)
    return x - HALF_WIDTH, y - HALF_HEIGHT, x + HALF_WIDTH, y + HALF_HEIGHT


def hits_taken(ram: Memory) -> int:
    return MAX_HP - ram[BOSS_HP]


def place_boss(ram: bytearray) -> None:
    clock = word(ram, BOSS_CLOCK)
    set_word(ram, BOSS_X, HOME_X + sway(clock, ROAM_PERIOD, ROAM_X))
    set_word(ram, BOSS_Y, HOME_Y + sway(clock, BOB_PERIOD, ROAM_Y))


def wake_boss(ram: bytearray) -> None:
    ram[BOSS_HP], ram[BOSS_FLASH], ram[BOSS_SLOW] = MAX_HP, 0, 0
    ram[BOSS_SPIT] = SPIT_EVERY[0]
    set_word(ram, BOSS_CLOCK, ROAM_PERIOD // 2)
    clear_drops(ram)
    place_boss(ram)


def bounce(ram: bytearray, speed: int) -> None:
    hero, center = hero_pixel(ram), boss_center(ram)
    dx, dy = hero[0] - center[0], hero[1] - center[1] - HALF_HEIGHT
    distance = sqrt(dx * dx + dy * dy) or 1.0
    let_go(ram)
    set_velocity(ram, round(dx * speed / distance), round(dy * speed / distance))


def strike(ram: bytearray) -> None:
    ram[BOSS_HP] -= 1
    ram[BOSS_FLASH] = HIT_FLASH
    signal(ram, BOSS_HIT)
    shake(ram, 12)
    center = boss_center(ram)
    popup(ram, POP_SMASH, hits_taken(ram), (center[0], center[1] - HALF_HEIGHT - 12))
    burst(ram, center, STEAM, 12, 14)
    burst(ram, center, SPLASH, 8, 12)
    bounce(ram, BOUNCE_SPEED)
    if not ram[BOSS_HP]:
        clear_drops(ram)
        ram[MODE], ram[MODE_TIMER] = FINALE, FINALE_FRAMES


def check_contact(ram: bytearray) -> None:
    if ram[BOSS_FLASH] or not overlaps(hero_box(ram), boss_box(ram)):
        return
    vx, vy = velocity(ram)
    if vx * vx + vy * vy >= HIT_SPEED * HIT_SPEED:
        strike(ram)
        return
    bounce(ram, BOUNCE_SPEED // 2)
    if not ram[BOSS_SLOW]:
        ram[BOSS_SLOW] = SLOW_FRAMES
        signal(ram, BOUNCE)
        hero = hero_pixel(ram)
        popup(ram, POP_SLOW, 0, (hero[0], hero[1] - 16))


def update_boss(ram: bytearray) -> None:
    hits = hits_taken(ram)
    set_word(ram, BOSS_CLOCK, (word(ram, BOSS_CLOCK) + 1 + hits // 2) % CLOCK_LIMIT)
    place_boss(ram)
    ram[BOSS_FLASH] = max(0, ram[BOSS_FLASH] - 1)
    ram[BOSS_SLOW] = max(0, ram[BOSS_SLOW] - 1)
    ram[BOSS_SPIT] = max(0, ram[BOSS_SPIT] - 1)
    if not ram[BOSS_SPIT]:
        ram[BOSS_SPIT] = SPIT_EVERY[hits]
        spit(ram, boss_center(ram), HALF_HEIGHT, SPIT_SPREAD[hits])
    check_contact(ram)
