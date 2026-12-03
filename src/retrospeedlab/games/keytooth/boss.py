from retrospeedlab.games.keytooth.body import DIRECTIONS, Body, foe_solid, place, point_at, travel
from retrospeedlab.games.keytooth.codes import BOSS_HIT, DENY, GLINT, MITE, SPARK
from retrospeedlab.games.keytooth.effects import shake, signal, spark
from retrospeedlab.games.keytooth.foes import aim, spawn
from retrospeedlab.games.keytooth.harm import hero_point, hurt, shielded
from retrospeedlab.games.keytooth.layout import (
    BITE_TIMER,
    BOSS_CALLED,
    BOSS_CYCLE,
    BOSS_DX,
    BOSS_DY,
    BOSS_FLASH,
    BOSS_HP,
    BOSS_MODE,
    BOSS_TIMER,
    BOSS_X,
    BOSS_Y,
)
from retrospeedlab.games.keytooth.pins import fire
from retrospeedlab.games.keytooth.plans import FloorPlan, Spot
from retrospeedlab.games.keytooth.tine import bite_point, bite_reach, biting
from retrospeedlab.games.keytooth.tuning import BITE_FRAMES
from retrospeedlab.games.shared.ram import Memory, signed_byte

BOSS_MAX_HP = 20
BOSS_HALF = 13
BOSS_REACH = 15
DRIFT, WINDUP, VOLLEY, CHARGE, DAZED, CALL = range(6)
EXPOSED = frozenset({WINDUP, DAZED, CALL})
HOME = (128, 88)
DRIFT_FRAMES = 80
ANGRY_DRIFT_FRAMES = 50
WINDUP_FRAMES = 30
VOLLEY_FRAMES = 40
SECOND_RING = 20
CHARGE_FRAMES = 40
DAZED_FRAMES = 50
DRIFT_SPEED = 10
HOLD_DISTANCE = 56
ANGRY_DRIFT_SPEED = 14
CHARGE_SPEED = 44
CHARGE_DIAGONAL = 31
FLASH_FRAMES = 16
WALL_SHAKE = 10
HIT_SHAKE = 5
PATTERN = (VOLLEY, CHARGE, VOLLEY, CHARGE, CHARGE)
STRAIGHT_RING = (0, 2, 4, 6)
CALLED_MITES = (Spot(MITE, 3, 3), Spot(MITE, 12, 3))
BYTE = 0xFF


def boss_body(ram: Memory, plan: FloorPlan) -> Body:
    return Body(BOSS_X, BOSS_Y, BOSS_HALF, foe_solid(ram, plan))


def boss_point(ram: Memory) -> tuple[int, int]:
    return point_at(ram, BOSS_X, BOSS_Y)


def angry(ram: Memory) -> bool:
    return ram[BOSS_HP] <= BOSS_MAX_HP // 2


def spawn_boss(ram: bytearray, plan: FloorPlan) -> None:
    ram[BOSS_HP], ram[BOSS_MODE], ram[BOSS_TIMER] = BOSS_MAX_HP, DRIFT, DRIFT_FRAMES
    ram[BOSS_FLASH], ram[BOSS_CYCLE], ram[BOSS_CALLED] = 0, 0, 0
    place(ram, boss_body(ram, plan), *HOME)


def switch(ram: bytearray, mode: int, frames: int) -> None:
    ram[BOSS_MODE], ram[BOSS_TIMER] = mode, frames


def sign(value: int) -> int:
    return (value > 0) - (value < 0)


def drift(ram: bytearray, body: Body, hero: tuple[int, int]) -> None:
    x, y = boss_point(ram)
    speed = ANGRY_DRIFT_SPEED if angry(ram) else DRIFT_SPEED
    if (hero[0] - x) ** 2 + (hero[1] - y) ** 2 > HOLD_DISTANCE**2:
        travel(ram, body, True, sign(hero[0] - x) * speed)
        travel(ram, body, False, sign(hero[1] - y) * speed)
    if not ram[BOSS_TIMER]:
        switch(ram, WINDUP, WINDUP_FRAMES)


def ring(ram: bytearray, directions: tuple[int, ...]) -> None:
    x, y = boss_point(ram)
    for direction in directions:
        fire(ram, x, y, direction)


def attack(ram: bytearray, hero: tuple[int, int]) -> None:
    if angry(ram) and not ram[BOSS_CALLED]:
        ram[BOSS_CALLED] = 1
        switch(ram, CALL, VOLLEY_FRAMES)
        return
    move = PATTERN[ram[BOSS_CYCLE] % len(PATTERN)]
    ram[BOSS_CYCLE] = (ram[BOSS_CYCLE] + 1) & BYTE
    if move == VOLLEY:
        ring(ram, tuple(range(len(DIRECTIONS))))
        switch(ram, VOLLEY, VOLLEY_FRAMES)
        return
    x, y = boss_point(ram)
    dx, dy = DIRECTIONS[aim(hero[0] - x, hero[1] - y)]
    ram[BOSS_DX], ram[BOSS_DY] = dx & BYTE, dy & BYTE
    switch(ram, CHARGE, CHARGE_FRAMES)


def charge(ram: bytearray, body: Body) -> None:
    dx, dy = signed_byte(ram, BOSS_DX), signed_byte(ram, BOSS_DY)
    speed = CHARGE_DIAGONAL if dx and dy else CHARGE_SPEED
    hit_x = bool(dx) and travel(ram, body, True, dx * speed)
    hit_y = bool(dy) and travel(ram, body, False, dy * speed)
    if hit_x or hit_y:
        shake(ram, WALL_SHAKE)
        signal(ram, DENY)
        switch(ram, DAZED, DAZED_FRAMES)
    elif not ram[BOSS_TIMER]:
        switch(ram, DRIFT, ANGRY_DRIFT_FRAMES if angry(ram) else DRIFT_FRAMES)


def settle(ram: bytearray, plan: FloorPlan) -> None:
    if ram[BOSS_MODE] == VOLLEY and angry(ram) and ram[BOSS_TIMER] == SECOND_RING:
        ring(ram, tuple(direction for direction in range(len(DIRECTIONS)) if direction not in STRAIGHT_RING))
    if ram[BOSS_MODE] == CALL and ram[BOSS_TIMER] == SECOND_RING:
        for spot in CALLED_MITES:
            spawn(ram, plan, spot)
    if not ram[BOSS_TIMER]:
        switch(ram, DRIFT, ANGRY_DRIFT_FRAMES if angry(ram) else DRIFT_FRAMES)


def steer_boss(ram: bytearray, plan: FloorPlan, hero: tuple[int, int]) -> None:
    mode, body = ram[BOSS_MODE], boss_body(ram, plan)
    if mode == DRIFT:
        drift(ram, body, hero)
    elif mode == WINDUP and not ram[BOSS_TIMER]:
        attack(ram, hero)
    elif mode == CHARGE:
        charge(ram, body)
    elif mode in (VOLLEY, CALL, DAZED):
        settle(ram, plan)


def within(first: tuple[int, int], second: tuple[int, int], reach: int) -> bool:
    return abs(first[0] - second[0]) < reach and abs(first[1] - second[1]) < reach


def exposed(ram: Memory) -> bool:
    return ram[BOSS_MODE] in EXPOSED


def clank(ram: bytearray) -> None:
    if ram[BITE_TIMER] == BITE_FRAMES - 1:
        spark(ram, *bite_point(ram), GLINT, 0)
        signal(ram, DENY)


def bite_boss(ram: bytearray, damage: int) -> bool:
    if ram[BOSS_FLASH] or not biting(ram):
        return False
    if not within(bite_point(ram), boss_point(ram), BOSS_HALF + bite_reach(ram)[1]):
        return False
    if not exposed(ram):
        clank(ram)
        return False
    ram[BOSS_HP] = max(0, ram[BOSS_HP] - damage)
    ram[BOSS_FLASH] = FLASH_FRAMES
    spark(ram, *bite_point(ram), SPARK, 0)
    shake(ram, HIT_SHAKE)
    signal(ram, BOSS_HIT)
    return not ram[BOSS_HP]


def update_boss(ram: bytearray, plan: FloorPlan, damage: int) -> bool:
    ram[BOSS_TIMER] = max(0, ram[BOSS_TIMER] - 1)
    ram[BOSS_FLASH] = max(0, ram[BOSS_FLASH] - 1)
    hero = hero_point(ram)
    steer_boss(ram, plan, hero)
    if not shielded(ram) and within(hero, boss_point(ram), BOSS_REACH):
        hurt(ram, *boss_point(ram))
    return bite_boss(ram, damage)
