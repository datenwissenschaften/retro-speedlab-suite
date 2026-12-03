from collections.abc import Callable

from retrospeedlab.games.caromfist.body import active_foes, arena, camera, hero_spot, sign
from retrospeedlab.games.caromfist.codes import (
    BOSS_CHARGE,
    BOSS_DAZED,
    BOSS_ENTER,
    BOSS_FLINCH,
    BOSS_HIT,
    BOSS_SHOVE,
    BOSS_WALK,
    BOSS_WINDUP,
    CHARGE,
    DUST,
    KIND_LETTERS,
)
from retrospeedlab.games.caromfist.crowd import spawn_foe
from retrospeedlab.games.caromfist.effects import burst, popup, shake, signal
from retrospeedlab.games.caromfist.harm import hurt_hero
from retrospeedlab.games.caromfist.layout import (
    AI_RNG,
    BOSS_CALL,
    BOSS_FACING,
    BOSS_FLASH,
    BOSS_HP,
    BOSS_POISE,
    BOSS_STATE,
    BOSS_TIMER,
    BOSS_VX,
    BOSS_X,
    BOSS_Y,
    FRAME,
    HERO_Z,
)
from retrospeedlab.games.caromfist.stage import current_boss
from retrospeedlab.games.caromfist.transitions import district_cleared
from retrospeedlab.games.caromfist.tuning import (
    BELT_BOTTOM,
    BELT_TOP,
    BOSS_ADDS,
    BOSS_CALL_FRAMES,
    BOSS_CHARGE_DAMAGE,
    BOSS_CHARGE_FRAMES,
    BOSS_DAZE_FRAMES,
    BOSS_ENTER_FRAMES,
    BOSS_FLINCH_FRAMES,
    BOSS_HALF,
    BOSS_REACH,
    BOSS_SHOVE_DAMAGE,
    BOSS_SHOVE_FRAMES,
    BOSS_WINDUP_FRAMES,
    POISE_LIMIT,
    SCREEN_WIDTH,
)
from retrospeedlab.games.shared.lcg import next_random
from retrospeedlab.games.shared.ram import Memory, set_byte, set_word, signed_byte, word

ENTRY_OFFSET = 20
START_Y = 188
REST_BASE, REST_SPREAD = 40, 60
LINE_UP = 6
BODY_REACH = 6
HIT_HEIGHT = 12
SHOVE_KNOCK = 3
CHARGE_KNOCK = 2
FLASH_FRAMES = 8
CAROM_PUSH = 3
HEAD = 24


def boss_spot(ram: Memory) -> tuple[int, int]:
    return word(ram, BOSS_X), ram[BOSS_Y]


def boss_facing(ram: Memory) -> int:
    return -1 if ram[BOSS_FACING] else 1


def set_boss(ram: bytearray, state: int, frames: int) -> None:
    ram[BOSS_STATE], ram[BOSS_TIMER] = state, frames


def rest(ram: bytearray) -> None:
    set_boss(ram, BOSS_WALK, REST_BASE + next_random(ram, AI_RNG) % REST_SPREAD)


def face_hero(ram: bytearray) -> None:
    turn = sign(hero_spot(ram)[0] - word(ram, BOSS_X))
    if turn:
        ram[BOSS_FACING] = int(turn < 0)


def wake_boss(ram: bytearray) -> None:
    set_word(ram, BOSS_X, camera(ram) + SCREEN_WIDTH + ENTRY_OFFSET)
    ram[BOSS_Y], ram[BOSS_HP], ram[BOSS_FACING] = START_Y, current_boss(ram).health, 1
    ram[BOSS_FLASH], ram[BOSS_POISE], ram[BOSS_CALL] = 0, 0, BOSS_CALL_FRAMES // 2
    set_byte(ram, BOSS_VX, 0)
    set_boss(ram, BOSS_ENTER, BOSS_ENTER_FRAMES)


def enter(ram: bytearray) -> None:
    set_word(ram, BOSS_X, word(ram, BOSS_X) - 1)
    if not ram[BOSS_TIMER]:
        rest(ram)


def stride(ram: bytearray) -> None:
    (hx, hy), (bx, by) = hero_spot(ram), boss_spot(ram)
    left, right = arena(ram)
    side = sign(bx - hx) or 1
    target = hx + side * BOSS_REACH
    if not left <= target <= right:
        target = hx - side * BOSS_REACH
    set_word(ram, BOSS_X, max(left, min(right, bx + sign(target - bx))))
    if ram[FRAME] % 2:
        ram[BOSS_Y] = max(BELT_TOP, min(BELT_BOTTOM, by + sign(hy - by)))


def walk(ram: bytearray) -> None:
    face_hero(ram)
    stride(ram)
    (hx, hy), (bx, by) = hero_spot(ram), boss_spot(ram)
    if ram[BOSS_TIMER] or abs(hy - by) > LINE_UP:
        return
    if abs(hx - bx) <= BOSS_REACH + BODY_REACH:
        set_boss(ram, BOSS_SHOVE, BOSS_SHOVE_FRAMES)
    else:
        set_boss(ram, BOSS_WINDUP, BOSS_WINDUP_FRAMES)


def windup(ram: bytearray) -> None:
    if ram[BOSS_TIMER]:
        return
    set_byte(ram, BOSS_VX, boss_facing(ram) * current_boss(ram).charge)
    signal(ram, CHARGE)
    set_boss(ram, BOSS_CHARGE, BOSS_CHARGE_FRAMES)


def rammed(ram: Memory) -> bool:
    (hx, hy), (bx, by) = hero_spot(ram), boss_spot(ram)
    return abs(hx - bx) < BOSS_HALF + BODY_REACH and abs(hy - by) < LINE_UP + 2 and ram[HERO_Z] < HIT_HEIGHT


def charge(ram: bytearray) -> None:
    left, right = arena(ram)
    x = word(ram, BOSS_X) + signed_byte(ram, BOSS_VX)
    set_word(ram, BOSS_X, max(left, min(right, x)))
    if rammed(ram):
        hurt_hero(ram, BOSS_CHARGE_DAMAGE, boss_facing(ram), CHARGE_KNOCK)
    if not left < x < right:
        burst(ram, boss_spot(ram), DUST, 10, 3)
        shake(ram, FLASH_FRAMES)
        signal(ram, BOSS_HIT)
        set_boss(ram, BOSS_DAZED, BOSS_DAZE_FRAMES)
    elif not ram[BOSS_TIMER]:
        rest(ram)


def shove(ram: bytearray) -> None:
    if ram[BOSS_TIMER] == BOSS_SHOVE_FRAMES // 2:
        (hx, hy), (bx, by) = hero_spot(ram), boss_spot(ram)
        reach = (hx - bx) * boss_facing(ram)
        if 0 <= reach <= BOSS_REACH + BODY_REACH * 2 and abs(hy - by) <= LINE_UP + 2:
            hurt_hero(ram, BOSS_SHOVE_DAMAGE, boss_facing(ram), SHOVE_KNOCK)
    if not ram[BOSS_TIMER]:
        face_hero(ram)
        set_boss(ram, BOSS_WINDUP, BOSS_WINDUP_FRAMES)


def recover(ram: bytearray) -> None:
    if not ram[BOSS_TIMER]:
        rest(ram)


BEHAVIOURS: dict[int, Callable[[bytearray], None]] = {
    BOSS_ENTER: enter,
    BOSS_WALK: walk,
    BOSS_WINDUP: windup,
    BOSS_CHARGE: charge,
    BOSS_DAZED: recover,
    BOSS_FLINCH: recover,
    BOSS_SHOVE: shove,
}


def call_adds(ram: bytearray) -> None:
    if ram[BOSS_CALL] or len(active_foes(ram)) >= BOSS_ADDS:
        return
    adds = current_boss(ram).adds
    if spawn_foe(ram, KIND_LETTERS[adds[next_random(ram, AI_RNG) % len(adds)]], bool(ram[FRAME] % 2)):
        ram[BOSS_CALL] = BOSS_CALL_FRAMES


def step_boss(ram: bytearray) -> None:
    if not ram[BOSS_HP]:
        return
    ram[BOSS_TIMER] = max(0, ram[BOSS_TIMER] - 1)
    ram[BOSS_FLASH] = max(0, ram[BOSS_FLASH] - 1)
    ram[BOSS_CALL] = max(0, ram[BOSS_CALL] - 1)
    if ram[BOSS_STATE] != BOSS_ENTER:
        call_adds(ram)
    BEHAVIOURS[ram[BOSS_STATE]](ram)


def flinch(ram: bytearray, punched: bool) -> None:
    state = ram[BOSS_STATE]
    if not punched:
        if state in (BOSS_WALK, BOSS_WINDUP):
            set_boss(ram, BOSS_FLINCH, BOSS_FLINCH_FRAMES)
        return
    if state not in (BOSS_WALK, BOSS_FLINCH):
        return
    ram[BOSS_POISE] += 1
    if ram[BOSS_POISE] >= POISE_LIMIT:
        ram[BOSS_POISE] = 0
        face_hero(ram)
        set_boss(ram, BOSS_SHOVE, BOSS_SHOVE_FRAMES)
    else:
        set_boss(ram, BOSS_FLINCH, BOSS_FLINCH_FRAMES)


def hurt_boss(ram: bytearray, damage: int, punched: bool, push: int) -> None:
    if not ram[BOSS_HP] or ram[BOSS_STATE] == BOSS_ENTER:
        return
    x, y = boss_spot(ram)
    ram[BOSS_HP] = max(0, ram[BOSS_HP] - damage)
    ram[BOSS_FLASH] = FLASH_FRAMES
    popup(ram, (x, y - HEAD), damage)
    signal(ram, BOSS_HIT)
    if not ram[BOSS_HP]:
        district_cleared(ram, (x, y - HEAD // 2))
        return
    left, right = arena(ram)
    set_word(ram, BOSS_X, max(left, min(right, x + push * CAROM_PUSH)))
    flinch(ram, punched)
