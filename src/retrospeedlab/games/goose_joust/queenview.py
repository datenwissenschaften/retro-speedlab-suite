import pyxel

from retrospeedlab.games.goose_joust.body import velocity
from retrospeedlab.games.goose_joust.codes import CROWN, RECOIL, SWOOP, WINDUP
from retrospeedlab.games.goose_joust.draw import glow, tinted, wrapped_sprite
from retrospeedlab.games.goose_joust.layout import BOSS, BOSS_FLASH, BOSS_HP, BOSS_STATE, FRAME
from retrospeedlab.games.goose_joust.palette import GOLD, RED, WHITE
from retrospeedlab.games.goose_joust.queen import queen_spot
from retrospeedlab.games.goose_joust.tuning import CROWN_FRAMES
from retrospeedlab.games.shared.ram import Memory

HALF, TALL = 16, 24
BEAT = 10
FALL_STEP = 2


def queen_look(ram: Memory) -> str:
    state = ram[BOSS_STATE]
    if state == SWOOP:
        return "Queen down"
    fast = 2 if state in (WINDUP, RECOIL) else 1
    return "Queen up" if ram[FRAME] * fast // BEAT % 2 else "Queen down"


def draw_queen(ram: Memory, mode: int, crown_left: int) -> None:
    if not ram[BOSS_HP] and mode != CROWN:
        return
    x, y = queen_spot(ram)
    if mode == CROWN:
        y += (CROWN_FRAMES - crown_left) // FALL_STEP
    flipped = velocity(ram, BOSS)[0] < 0
    if ram[BOSS_STATE] == WINDUP:
        glow(x + (-12 if flipped else 12), y - 18, 6 + ram[FRAME] // 3 % 3, RED, 0.45)
    if ram[BOSS_FLASH] and ram[FRAME] // 2 % 2 or mode == CROWN and ram[FRAME] // 4 % 2:
        tinted(WHITE)
    wrapped_sprite(queen_look(ram), x - HALF, y - TALL, flipped)
    pyxel.pal()
    if ram[BOSS_STATE] == WINDUP:
        pyxel.pset(x + (-13 if flipped else 13), y - 20, GOLD)
