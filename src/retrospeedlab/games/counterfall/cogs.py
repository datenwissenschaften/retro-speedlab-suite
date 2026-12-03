from retrospeedlab.games.counterfall.codes import SPARK, SPIT
from retrospeedlab.games.counterfall.effects import burst, signal
from retrospeedlab.games.counterfall.hazards import kill, touches
from retrospeedlab.games.counterfall.layout import (
    BOSS_SPIT,
    COG_ACTIVE,
    COG_DIRECTION,
    COG_SIZE,
    COG_SLOTS,
    COG_SURFACE,
    COG_X,
    COGS,
    GRAVITY,
)
from retrospeedlab.games.counterfall.solids import hero_pixel
from retrospeedlab.games.counterfall.tuning import SAW_REACH
from retrospeedlab.games.shared.ram import Memory

COG_SPEED = 2
SPIT_EVERY = 110
FLOOR_LINE = 177
CEILING_LINE = 31
LEFT_LIMIT, RIGHT_LIMIT = 12, 244
COGS_END = COGS + COG_SLOTS * COG_SIZE


def cog_center(ram: Memory, slot: int) -> tuple[int, int]:
    base = COGS + slot * COG_SIZE
    return ram[base + COG_X], CEILING_LINE if ram[base + COG_SURFACE] else FLOOR_LINE


def clear_cogs(ram: bytearray) -> None:
    ram[COGS:COGS_END] = bytes(COGS_END - COGS)
    ram[BOSS_SPIT] = 0


def spit(ram: bytearray, x: int) -> None:
    for slot in range(COG_SLOTS):
        base = COGS + slot * COG_SIZE
        if ram[base + COG_ACTIVE]:
            continue
        ram[base + COG_ACTIVE], ram[base + COG_X] = 1, x
        ram[base + COG_SURFACE] = ram[GRAVITY]
        ram[base + COG_DIRECTION] = int(hero_pixel(ram)[0] < x)
        burst(ram, cog_center(ram, slot), SPARK, 6, 8)
        signal(ram, SPIT)
        return


def roll(ram: bytearray) -> None:
    for slot in range(COG_SLOTS):
        base = COGS + slot * COG_SIZE
        if not ram[base + COG_ACTIVE]:
            continue
        x = ram[base + COG_X] + (-COG_SPEED if ram[base + COG_DIRECTION] else COG_SPEED)
        if not LEFT_LIMIT <= x <= RIGHT_LIMIT:
            ram[base + COG_ACTIVE] = 0
            continue
        ram[base + COG_X] = x
        if touches(ram, cog_center(ram, slot), SAW_REACH):
            kill(ram)


def update_cogs(ram: bytearray, spout: int) -> None:
    ram[BOSS_SPIT] += 1
    if ram[BOSS_SPIT] >= SPIT_EVERY:
        ram[BOSS_SPIT] = 0
        spit(ram, spout)
    roll(ram)
