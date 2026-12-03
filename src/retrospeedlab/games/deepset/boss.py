from retrospeedlab.games.deepset.body import Box, hero_box, hero_center, overlaps
from retrospeedlab.games.deepset.codes import (
    BOSS_HIT,
    BOSS_RISE,
    CHIP,
    EMBER,
    EXPOSED,
    LURK,
    POP_GNAW,
    RISE,
    SINK,
    SLAG,
    SPARK,
    SPIT,
)
from retrospeedlab.games.deepset.combo import score_kill
from retrospeedlab.games.deepset.depths import DEPTHS, in_nest
from retrospeedlab.games.deepset.effects import burst, popup, shake, signal
from retrospeedlab.games.deepset.grid import Depth
from retrospeedlab.games.deepset.harm import hurt
from retrospeedlab.games.deepset.layout import (
    AMMO,
    BOSS_CYCLES,
    BOSS_FLASH,
    BOSS_HP,
    BOSS_MODE,
    BOSS_TIMER,
    BOSS_X,
    GROUNDED,
    HERO_VY,
)
from retrospeedlab.games.deepset.layout import (
    BOSS_RISE as BOSS_HEIGHT,
)
from retrospeedlab.games.deepset.pellets import launch
from retrospeedlab.games.deepset.plans import BOSS_DEPTH
from retrospeedlab.games.deepset.terrain import melt
from retrospeedlab.games.deepset.tuning import (
    COLUMNS,
    HERO_HEIGHT,
    MAX_AMMO,
    SCREEN_WIDTH,
    STOMP_BOUNCE,
    STOMP_DEPTH,
    TILE,
)
from retrospeedlab.games.shared.ram import Memory, set_word, signed_word

MAX_HP = 36
STOMP_DAMAGE = 3
SHOT_GUARD = 12
BODY_WIDTH = 40
TALL = 44
RISE_STEP, SINK_STEP = 4, 3
CROWN_DEPTH = 10
LEFT_LIMIT, RIGHT_LIMIT = 52, 204
LURK_BASE, EXPOSED_BASE = 36, 64
SPIT_EVERY = 34
SPIT_SPREAD = 44
HIT_SHAKE = 4
BYTE_LIMIT = 0xFF
NEST = DEPTHS[BOSS_DEPTH]
SLAG_ROW = next(row for row in range(NEST.rows) if NEST.code(COLUMNS // 2, row) == SLAG)
SLAG_TOP = SLAG_ROW * TILE


def boss_box(ram: Memory) -> Box:
    height = ram[BOSS_HEIGHT]
    return ram[BOSS_X] - BODY_WIDTH // 2, SLAG_TOP - height, BODY_WIDTH, height


def boss_center(ram: Memory) -> tuple[int, int]:
    return ram[BOSS_X], SLAG_TOP - ram[BOSS_HEIGHT] // 2


def vulnerable(ram: Memory) -> bool:
    return in_nest(ram) and ram[BOSS_HP] > 0 and ram[BOSS_HEIGHT] > 0


def wake_boss(ram: bytearray) -> None:
    ram[BOSS_HP], ram[BOSS_MODE], ram[BOSS_TIMER] = MAX_HP, LURK, LURK_BASE + MAX_HP
    ram[BOSS_X], ram[BOSS_HEIGHT], ram[BOSS_FLASH], ram[BOSS_CYCLES] = SCREEN_WIDTH // 2, 0, 0, 0


def wound(ram: bytearray, damage: int) -> None:
    ram[BOSS_HP] = max(0, ram[BOSS_HP] - damage)
    ram[BOSS_FLASH] = SHOT_GUARD
    signal(ram, BOSS_HIT)
    shake(ram, HIT_SHAKE)
    burst(ram, boss_center(ram), CHIP, 6, 12)


def strike_boss(ram: bytearray, sweep: Box) -> bool:
    if not vulnerable(ram) or not overlaps(sweep, boss_box(ram)):
        return False
    if not ram[BOSS_FLASH]:
        wound(ram, 1)
    return True


def gnaw(ram: bytearray, depth: Depth) -> None:
    left, _, width, _ = boss_box(ram)
    melted = [melt(ram, depth, column, SLAG_ROW) for column in range(left // TILE, (left + width) // TILE + 1)]
    if any(melted):
        popup(ram, (ram[BOSS_X], SLAG_TOP - TILE), POP_GNAW, 0)
    burst(ram, (ram[BOSS_X], SLAG_TOP), EMBER, 10, 14)


def lurk(ram: bytearray, depth: Depth) -> None:
    if ram[BOSS_TIMER]:
        return
    ram[BOSS_MODE] = RISE
    signal(ram, BOSS_RISE)
    gnaw(ram, depth)


def rise(ram: bytearray) -> None:
    ram[BOSS_HEIGHT] = min(TALL, ram[BOSS_HEIGHT] + RISE_STEP)
    if ram[BOSS_HEIGHT] == TALL:
        ram[BOSS_MODE], ram[BOSS_TIMER] = EXPOSED, EXPOSED_BASE + ram[BOSS_HP]


def exposed(ram: bytearray) -> None:
    if ram[BOSS_TIMER] % SPIT_EVERY == SPIT_EVERY // 2:
        x, y = hero_center(ram)
        mouth = (ram[BOSS_X], SLAG_TOP - TALL + CROWN_DEPTH)
        for offset in (-SPIT_SPREAD, 0, SPIT_SPREAD):
            launch(ram, mouth, (x + offset, y))
        signal(ram, SPIT)
    if not ram[BOSS_TIMER]:
        ram[BOSS_MODE] = SINK


def sink(ram: bytearray) -> None:
    ram[BOSS_HEIGHT] = max(0, ram[BOSS_HEIGHT] - SINK_STEP)
    if not ram[BOSS_HEIGHT]:
        ram[BOSS_MODE], ram[BOSS_TIMER] = LURK, LURK_BASE + ram[BOSS_HP]
        ram[BOSS_X] = max(LEFT_LIMIT, min(RIGHT_LIMIT, hero_center(ram)[0]))
        ram[BOSS_CYCLES] = min(BYTE_LIMIT, ram[BOSS_CYCLES] + 1)


def stomped(ram: bytearray) -> bool:
    hero, body = hero_box(ram), boss_box(ram)
    falling = signed_word(ram, HERO_VY) >= 0 and not ram[GROUNDED]
    on_crown = hero[1] + HERO_HEIGHT <= body[1] + STOMP_DEPTH and ram[BOSS_HEIGHT] >= CROWN_DEPTH
    return falling and on_crown


def collide(ram: bytearray) -> None:
    if not vulnerable(ram) or not overlaps(hero_box(ram), boss_box(ram)):
        return
    if not stomped(ram):
        hurt(ram)
        return
    if not ram[BOSS_FLASH]:
        wound(ram, STOMP_DAMAGE)
        ram[BOSS_MODE] = SINK
        score_kill(ram, hero_center(ram))
    set_word(ram, HERO_VY, -STOMP_BOUNCE)
    ram[AMMO] = MAX_AMMO
    burst(ram, hero_center(ram), SPARK, 8, 12)


def update_boss(ram: bytearray, depth: Depth) -> None:
    ram[BOSS_FLASH] = max(0, ram[BOSS_FLASH] - 1)
    ram[BOSS_TIMER] = max(0, ram[BOSS_TIMER] - 1)
    mode = ram[BOSS_MODE]
    if mode == LURK:
        lurk(ram, depth)
    elif mode == RISE:
        rise(ram)
    elif mode == EXPOSED:
        exposed(ram)
    else:
        sink(ram)
    collide(ram)
