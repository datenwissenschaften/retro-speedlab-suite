from retrospeedlab.games.fusehop.chambers import Chamber
from retrospeedlab.games.fusehop.codes import ARMOR_BANNER, BORER_BANNER, BORER_HIT, CLANG, CRATE, DUST, FLOOR
from retrospeedlab.games.fusehop.effects import banner, burst, shake, signal
from retrospeedlab.games.fusehop.grid import kind, screen_point, set_kind
from retrospeedlab.games.fusehop.layout import (
    AIRBORNE,
    BORER_DRILL,
    BORER_FLASH,
    BORER_HP,
    BORER_LEG,
    BORER_VENT,
    BORER_X,
    BORER_Y,
    HERO_X,
    HERO_Y,
)
from retrospeedlab.games.fusehop.tuning import (
    ANGRY_DRILL_FRAMES,
    ANGRY_HP,
    BORER_FLASH_FRAMES,
    BORER_LIFE,
    BORER_REACH,
    BORER_SIZE,
    COLUMNS,
    DRILL_FRAMES,
    FIRST_DRILL_FRAMES,
    SHAKE_FRAMES,
    TILE,
    VENT_FRAMES,
)
from retrospeedlab.games.shared.ram import Memory

HALF_BORER = BORER_SIZE // 2


def start_borer(ram: bytearray, chamber: Chamber) -> None:
    ram[BORER_FLASH], ram[BORER_LEG], ram[BORER_VENT], ram[BORER_DRILL] = 0, 1, 0, FIRST_DRILL_FRAMES
    if not chamber.borer_path:
        ram[BORER_HP], ram[BORER_X], ram[BORER_Y] = 0, 0, 0
        return
    column, row = chamber.borer_path[0]
    ram[BORER_HP], ram[BORER_X], ram[BORER_Y] = BORER_LIFE, column * TILE, row * TILE


def borer_active(ram: Memory) -> bool:
    return bool(ram[BORER_HP])


def borer_tiles(ram: Memory) -> set[int]:
    left, top = ram[BORER_X], ram[BORER_Y]
    columns = range(left // TILE, (left + BORER_SIZE - 1) // TILE + 1)
    rows = range(top // TILE, (top + BORER_SIZE - 1) // TILE + 1)
    return {row * COLUMNS + column for row in rows for column in columns}


def borer_center(ram: Memory) -> tuple[int, int]:
    return ram[BORER_X] + HALF_BORER, ram[BORER_Y] + HALF_BORER


def bore(ram: bytearray) -> None:
    for tile in borer_tiles(ram):
        if kind(ram, tile) == CRATE:
            set_kind(ram, tile, FLOOR)
            burst(ram, screen_point(borer_center(ram)), DUST, 6, 2)


def toward(value: int, goal: int) -> int:
    return value + (goal > value) - (goal < value)


def venting(ram: Memory) -> bool:
    return bool(ram[BORER_VENT])


def drill_frames(ram: Memory) -> int:
    return ANGRY_DRILL_FRAMES if ram[BORER_HP] <= ANGRY_HP else DRILL_FRAMES


def move_borer(ram: bytearray, chamber: Chamber) -> None:
    ram[BORER_FLASH] = max(0, ram[BORER_FLASH] - 1)
    if ram[BORER_VENT]:
        ram[BORER_VENT] -= 1
        if not ram[BORER_VENT]:
            ram[BORER_DRILL] = drill_frames(ram)
        return
    ram[BORER_DRILL] = max(0, ram[BORER_DRILL] - 1)
    if not ram[BORER_DRILL]:
        ram[BORER_VENT] = VENT_FRAMES
        burst(ram, screen_point(borer_center(ram)), DUST, 10, 2)
    path = chamber.borer_path
    for _ in range(2 if ram[BORER_HP] <= ANGRY_HP else 1):
        leg = ram[BORER_LEG] % len(path)
        goal_x, goal_y = path[leg][0] * TILE, path[leg][1] * TILE
        ram[BORER_X], ram[BORER_Y] = toward(ram[BORER_X], goal_x), toward(ram[BORER_Y], goal_y)
        if (ram[BORER_X], ram[BORER_Y]) == (goal_x, goal_y):
            ram[BORER_LEG] = (leg + 1) % len(path)
    bore(ram)


def hit_borer(ram: bytearray) -> None:
    if ram[BORER_FLASH] or not ram[BORER_HP]:
        return
    if not ram[BORER_VENT]:
        banner(ram, ARMOR_BANNER, 0)
        signal(ram, CLANG)
        return
    ram[BORER_FLASH] = BORER_FLASH_FRAMES
    ram[BORER_HP] -= 1
    ram[BORER_VENT], ram[BORER_DRILL] = 0, drill_frames(ram)
    banner(ram, BORER_BANNER, ram[BORER_HP])
    shake(ram, SHAKE_FRAMES * 2)
    signal(ram, BORER_HIT)


def touching_borer(ram: Memory) -> bool:
    if not ram[BORER_HP] or ram[AIRBORNE]:
        return False
    x, y = borer_center(ram)
    reach = HALF_BORER + BORER_REACH
    return abs(ram[HERO_X] - x) < reach and abs(ram[HERO_Y] - y) < reach
