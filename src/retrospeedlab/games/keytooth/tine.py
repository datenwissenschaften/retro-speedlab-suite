from retrospeedlab.games.keytooth.body import DIRECTIONS, Body, hero_solid, nudge, travel
from retrospeedlab.games.keytooth.codes import BITE, COIL, DASH, DUST, FANG
from retrospeedlab.games.keytooth.effects import spark
from retrospeedlab.games.keytooth.harm import hero_point
from retrospeedlab.games.keytooth.layout import (
    BITE_COOLDOWN,
    BITE_HITS,
    BITE_TIMER,
    BUFFER_TIMER,
    BUFFERED,
    DASH_COOLDOWN,
    DASH_TIMER,
    DENY_TIMER,
    FACING,
    HERO_X,
    HERO_Y,
    INVULNERABLE,
    KNOCK_DX,
    KNOCK_DY,
    KNOCK_TIMER,
    RELICS,
    STRIDE,
)
from retrospeedlab.games.keytooth.plans import FloorPlan
from retrospeedlab.games.keytooth.tuning import (
    BITE_ACTIVE,
    BITE_FRAMES,
    BITE_RADIUS,
    BITE_REACH,
    BUFFER_FRAMES,
    COIL_COOLDOWN,
    CORNER_ASSIST,
    DASH_FRAMES,
    DASH_SPEED,
    DIAGONAL_WALK_SPEED,
    FANG_RADIUS,
    FANG_REACH,
    HERO_HALF,
    KNOCK_SPEED,
    LUNGE_FRAMES,
    LUNGE_SPEED,
    SUBPIXELS,
    WALK_SPEED,
)
from retrospeedlab.games.keytooth.tuning import BITE_COOLDOWN as BITE_REST
from retrospeedlab.games.keytooth.tuning import (
    DASH_COOLDOWN as DASH_REST,
)
from retrospeedlab.games.shared.pad import DOWN, LEFT, RIGHT, UP, A, B
from retrospeedlab.games.shared.ram import Memory, signed_byte

DIAGONAL_SHARE = 70
PERCENT = 100
TIMERS = (INVULNERABLE, BITE_COOLDOWN, DASH_COOLDOWN, DENY_TIMER)
BYTE = 0xFF


def stick(held: int) -> tuple[int, int]:
    return bool(held & RIGHT) - bool(held & LEFT), bool(held & DOWN) - bool(held & UP)


def owns(ram: Memory, relic: int) -> bool:
    return bool(ram[RELICS] >> relic & 1)


def hero_body(ram: Memory, plan: FloorPlan) -> Body:
    return Body(HERO_X, HERO_Y, HERO_HALF, hero_solid(ram, plan))


def biting(ram: Memory) -> bool:
    return ram[BITE_TIMER] > BITE_FRAMES - BITE_ACTIVE


def bite_reach(ram: Memory) -> tuple[int, int]:
    return (FANG_REACH, FANG_RADIUS) if owns(ram, FANG) else (BITE_REACH, BITE_RADIUS)


def scaled(dx: int, dy: int, amount: int) -> tuple[int, int]:
    if dx and dy:
        amount = amount * DIAGONAL_SHARE // PERCENT
    return dx * amount, dy * amount


def bite_point(ram: Memory) -> tuple[int, int]:
    x, y = hero_point(ram)
    dx, dy = scaled(*DIRECTIONS[ram[FACING]], bite_reach(ram)[0])
    return x + dx, y + dy


def shove(ram: bytearray, body: Body, dx: int, dy: int) -> tuple[bool, bool]:
    blocked_x = bool(dx) and travel(ram, body, True, dx)
    blocked_y = bool(dy) and travel(ram, body, False, dy)
    return blocked_x, blocked_y


def walk(ram: bytearray, body: Body, dx: int, dy: int) -> None:
    if not dx and not dy:
        ram[STRIDE] = 0
        return
    speed = DIAGONAL_WALK_SPEED if dx and dy else WALK_SPEED
    blocked_x, blocked_y = shove(ram, body, dx * speed, dy * speed)
    if blocked_x and not dy:
        nudge(ram, body, True, dx, CORNER_ASSIST)
    if blocked_y and not dx:
        nudge(ram, body, False, dy, CORNER_ASSIST)
    ram[STRIDE] = (ram[STRIDE] + 1) & BYTE


def remember(ram: bytearray, pressed: int) -> None:
    if pressed & (A | B):
        ram[BUFFERED], ram[BUFFER_TIMER] = pressed & (A | B), BUFFER_FRAMES
        return
    ram[BUFFER_TIMER] = max(0, ram[BUFFER_TIMER] - 1)
    if not ram[BUFFER_TIMER]:
        ram[BUFFERED] = 0


def start_dash(ram: bytearray) -> None:
    ram[DASH_TIMER], ram[BITE_TIMER], ram[BUFFERED] = DASH_FRAMES, 0, 0
    ram[DASH_COOLDOWN] = COIL_COOLDOWN if owns(ram, COIL) else DASH_REST
    x, y = bite_point(ram)
    spark(ram, x, y, DUST, 0)


def start_bite(ram: bytearray) -> None:
    ram[BITE_TIMER], ram[BITE_COOLDOWN], ram[BITE_HITS] = BITE_FRAMES, BITE_REST, 0
    ram[BUFFERED] &= ~A & BYTE


def act(ram: bytearray) -> int:
    if ram[BUFFERED] & B and not ram[DASH_COOLDOWN]:
        start_dash(ram)
        return DASH
    if ram[BUFFERED] & A and not ram[BITE_COOLDOWN]:
        start_bite(ram)
        return BITE
    return 0


def update_tine(ram: bytearray, plan: FloorPlan, held: int, pressed: int) -> int:
    for address in TIMERS:
        ram[address] = max(0, ram[address] - 1)
    remember(ram, pressed)
    body = hero_body(ram, plan)
    if ram[KNOCK_TIMER]:
        ram[KNOCK_TIMER] -= 1
        step = KNOCK_SPEED * SUBPIXELS
        shove(ram, body, signed_byte(ram, KNOCK_DX) * step, signed_byte(ram, KNOCK_DY) * step)
        return 0
    if ram[DASH_TIMER]:
        ram[DASH_TIMER] -= 1
        shove(ram, body, *scaled(*DIRECTIONS[ram[FACING]], DASH_SPEED))
        return 0
    dx, dy = stick(held)
    if dx or dy:
        ram[FACING] = DIRECTIONS.index((dx, dy))
    event = act(ram)
    if event == DASH:
        return event
    if ram[BITE_TIMER]:
        ram[BITE_TIMER] -= 1
        if ram[BITE_TIMER] >= BITE_FRAMES - LUNGE_FRAMES:
            shove(ram, body, *scaled(*DIRECTIONS[ram[FACING]], LUNGE_SPEED))
            return event
    walk(ram, body, dx, dy)
    return event
