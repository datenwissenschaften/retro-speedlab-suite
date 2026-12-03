import pyxel

from retrospeedlab.games.keytooth import layout as at
from retrospeedlab.games.keytooth.boss import BOSS_MAX_HP, DAZED, WINDUP, angry, boss_point, exposed
from retrospeedlab.games.keytooth.codes import DEFEAT
from retrospeedlab.games.keytooth.draw import faded, glow, shadow, solid, sprite, tinted
from retrospeedlab.games.keytooth.palette import BONE, DUSK, GOLD, INK, PLUM, RED, RUST, STONE
from retrospeedlab.games.keytooth.sheet import FONT
from retrospeedlab.games.keytooth.stage import cleared, floor_plan
from retrospeedlab.games.keytooth.tuning import SCREEN_WIDTH
from retrospeedlab.games.shared.font import text_width, write_shadowed
from retrospeedlab.games.shared.ram import Memory

BOSS_HALF = 16
STAR_COUNT = 3
STAR_RADIUS = 12
STAR_TURN = 360 / 64
BAR_WIDTH = 120
BAR_HEIGHT = 5
BAR_TOP = 20
LABEL = "LOCKWARDEN"


def boss_here(ram: Memory) -> bool:
    if ram[at.MODE] == DEFEAT:
        return True
    return floor_plan(ram).room(ram[at.ROOM]).boss and not cleared(ram, ram[at.ROOM])


def draw_dazed(x: int, y: int, frame: int) -> None:
    for index in range(STAR_COUNT):
        angle = frame * STAR_TURN + index * 360 / STAR_COUNT
        sx, sy = x + int(STAR_RADIUS * pyxel.cos(angle)), y + int(STAR_RADIUS * pyxel.sin(angle) / 2)
        pyxel.pset(sx, sy, GOLD)
        pyxel.pset(sx + 1, sy, BONE)


def draw_boss(ram: Memory, top: int) -> None:
    if not boss_here(ram):
        return
    x, y = boss_point(ram)
    frame, mode = ram[at.FRAME], ram[at.BOSS_MODE]
    shake = (frame % 2 * 2 - 1) if mode == WINDUP else 0
    shadow(x, top + y + BOSS_HALF, 30, INK)
    if exposed(ram):
        glow(x, top + y + 4, 12, RED, 0.25 + 0.15 * (frame // 4 % 2))
    if ram[at.MODE] == DEFEAT and frame % 2:
        tinted(GOLD)
    elif ram[at.BOSS_FLASH] and frame % 2:
        tinted(BONE)
    else:
        if angry(ram):
            pyxel.pal(PLUM, RUST)
        if not exposed(ram):
            pyxel.pal(BONE, STONE)
            pyxel.pal(RED, DUSK)
    sprite("Lockwarden", x - BOSS_HALF + shake, top + y - BOSS_HALF, False)
    pyxel.pal()
    if mode == DAZED and ram[at.MODE] != DEFEAT:
        draw_dazed(x, top + y - BOSS_HALF, frame)


def draw_boss_bar(ram: Memory, top: int) -> None:
    if not boss_here(ram) or ram[at.MODE] == DEFEAT:
        return
    left = (SCREEN_WIDTH - BAR_WIDTH) // 2
    bar_top = top + BAR_TOP
    faded(0.8)
    pyxel.rect(left - 6, bar_top - 3, BAR_WIDTH + 12, BAR_HEIGHT + 17, INK)
    solid()
    write_shadowed(FONT, (SCREEN_WIDTH - text_width(LABEL, 1)) // 2, bar_top, LABEL, (RED, INK), 1)
    pyxel.rect(left - 1, bar_top + 9, BAR_WIDTH + 2, BAR_HEIGHT + 2, INK)
    pyxel.rect(left, bar_top + 10, BAR_WIDTH, BAR_HEIGHT, DUSK)
    pyxel.rect(left, bar_top + 10, BAR_WIDTH * ram[at.BOSS_HP] // BOSS_MAX_HP, BAR_HEIGHT, RED)
