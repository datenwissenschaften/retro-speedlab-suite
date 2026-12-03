from collections.abc import Callable

from retrospeedlab.games.drumfort.cast import DEFENDERS
from retrospeedlab.games.drumfort.codes import (
    BIG_BOOM,
    BOOMED,
    BULWARK,
    CHIMED,
    COG_POP,
    CORKER,
    FUSE,
    SPARKER,
    WINDER,
    ZAPPED,
)
from retrospeedlab.games.drumfort.drum import lane_of_row, slot, turning
from retrospeedlab.games.drumfort.effects import add_cogs, flyer, popup, shake, signal, spark, zap
from retrospeedlab.games.drumfort.grid import COLUMNS, LANES, column_center, lane_foot
from retrospeedlab.games.drumfort.harm import damage
from retrospeedlab.games.drumfort.layout import (
    DEFENDER_AUX,
    DEFENDER_FLASH,
    DEFENDER_KIND,
    DEFENDER_TIMER,
    GARRISON_SIZE,
)
from retrospeedlab.games.drumfort.roster import foe_front, foe_x, foes_between
from retrospeedlab.games.drumfort.shots import fire_cork
from retrospeedlab.games.drumfort.tuning import (
    BLAST_DAMAGE,
    BLAST_REACH,
    FUSE_FRAMES,
    FUSE_REACH,
    RECOIL_FRAMES,
    SCREEN_RIGHT,
    SHAKE_BLAST,
    WIND_COGS,
    ZAP_DAMAGE,
    ZAP_REACH,
)

MUZZLE = 8
BEHIND = 12
WIND_RISE = 20
BLAST_LANES = (-1, 0, 1)
Post = tuple[int, int, int]


def wind(ram: bytearray, base: int, lane: int, x: int) -> None:
    if ram[base + DEFENDER_TIMER]:
        return
    ram[base + DEFENDER_TIMER] = DEFENDERS[WINDER].reload
    ram[base + DEFENDER_AUX] = RECOIL_FRAMES
    add_cogs(ram, WIND_COGS)
    popup(ram, x, lane_foot(lane) - WIND_RISE, WIND_COGS, COG_POP)
    flyer(ram, x, lane_foot(lane) - WIND_RISE)
    signal(ram, CHIMED)


def cork(ram: bytearray, base: int, lane: int, x: int) -> None:
    if ram[base + DEFENDER_TIMER] or not foes_between(ram, lane, x - BEHIND, SCREEN_RIGHT):
        return
    if fire_cork(ram, lane, x + MUZZLE):
        ram[base + DEFENDER_TIMER] = DEFENDERS[CORKER].reload
        ram[base + DEFENDER_AUX] = RECOIL_FRAMES


def spark_lane(ram: bytearray, base: int, lane: int, x: int) -> None:
    targets = foes_between(ram, lane, x - BEHIND, x + ZAP_REACH)
    if ram[base + DEFENDER_TIMER] or not targets:
        return
    ram[base + DEFENDER_TIMER] = DEFENDERS[SPARKER].reload
    ram[base + DEFENDER_AUX] = RECOIL_FRAMES
    zap(ram, lane, x + MUZZLE, max(foe_x(ram, target) for target in targets))
    signal(ram, ZAPPED)
    for target in targets:
        damage(ram, target, ZAP_DAMAGE, True)


def blast(ram: bytearray, base: int, lane: int, x: int) -> None:
    ram[base : base + GARRISON_SIZE] = bytes(GARRISON_SIZE)
    spark(ram, x, lane_foot(lane) - 10, BIG_BOOM)
    shake(ram, SHAKE_BLAST)
    signal(ram, BOOMED)
    for offset in BLAST_LANES:
        if 0 <= lane + offset < LANES:
            for target in foes_between(ram, lane + offset, x - BLAST_REACH, x + BLAST_REACH):
                damage(ram, target, BLAST_DAMAGE, True)


def fuse(ram: bytearray, base: int, lane: int, x: int) -> None:
    if ram[base + DEFENDER_AUX]:
        ram[base + DEFENDER_AUX] -= 1
        if not ram[base + DEFENDER_AUX]:
            blast(ram, base, lane, x)
        return
    near = foes_between(ram, lane, x - BEHIND, SCREEN_RIGHT)
    if any(foe_front(ram, target) <= x + FUSE_REACH for target in near):
        ram[base + DEFENDER_AUX] = FUSE_FRAMES


def idle(ram: bytearray, base: int, lane: int, x: int) -> None:
    return


ACTIONS: dict[int, Callable[[bytearray, int, int, int], None]] = {
    WINDER: wind,
    CORKER: cork,
    BULWARK: idle,
    SPARKER: spark_lane,
    FUSE: fuse,
}


def settle(ram: bytearray, base: int) -> None:
    ram[base + DEFENDER_FLASH] = max(0, ram[base + DEFENDER_FLASH] - 1)
    ram[base + DEFENDER_TIMER] = max(0, ram[base + DEFENDER_TIMER] - 1)
    if ram[base + DEFENDER_KIND] != FUSE:
        ram[base + DEFENDER_AUX] = max(0, ram[base + DEFENDER_AUX] - 1)


def posts(ram: bytearray) -> list[Post]:
    return [
        (slot(row, column), lane_of_row(ram, row), column)
        for row in range(LANES)
        for column in range(COLUMNS)
        if ram[slot(row, column) + DEFENDER_KIND]
    ]


def update_garrison(ram: bytearray) -> None:
    moving = turning(ram)
    for base, lane, column in posts(ram):
        settle(ram, base)
        if not moving and ram[base + DEFENDER_KIND]:
            ACTIONS[ram[base + DEFENDER_KIND]](ram, base, lane, column_center(column))
