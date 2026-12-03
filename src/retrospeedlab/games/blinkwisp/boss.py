from retrospeedlab.games.blinkwisp.blueprint import Room
from retrospeedlab.games.blinkwisp.body import hero_center
from retrospeedlab.games.blinkwisp.codes import BOSS_HIT, DEFEAT, GLINT, SPARK, TINK
from retrospeedlab.games.blinkwisp.effects import burst, feat, shake, signal
from retrospeedlab.games.blinkwisp.gloam import (
    ARRIVED,
    FEED,
    FEED_FRAMES,
    FEED_LIFT,
    HALF_HEIGHT,
    HALF_WIDTH,
    HIT_SHIELD,
    HOME,
    MAX_HP,
    MOTH_LIMIT,
    ROAM,
    ROAM_SPEED,
    SEEK,
    SEEK_SPEED,
    SPAWN_FRAMES,
    phase,
    roam_point,
)
from retrospeedlab.games.blinkwisp.grid import cell_center
from retrospeedlab.games.blinkwisp.harm import hurt, shielded
from retrospeedlab.games.blinkwisp.layout import (
    BLINK_GLOW,
    BOSS_HP,
    BOSS_INVULNERABLE,
    BOSS_MODE,
    BOSS_PATH,
    BOSS_SPAWN,
    BOSS_TARGET,
    BOSS_TIMER,
    BOSS_X,
    BOSS_Y,
    LIT,
    MOTH_ALIVE,
    WISP_FIRE,
    WISP_FLYING,
)
from retrospeedlab.games.blinkwisp.modes import cue
from retrospeedlab.games.blinkwisp.moths import SLOTS, add_moth, living
from retrospeedlab.games.blinkwisp.tuning import BURST_REACH, DEFEAT_FRAMES, SUBPIXELS
from retrospeedlab.games.blinkwisp.wisp import fizzle, wisp_center
from retrospeedlab.games.shared.ram import Memory, set_word, word

HIT_POINTS = 500
DEFEAT_SHAKE = 30


def boss_center(ram: Memory) -> tuple[int, int]:
    return word(ram, BOSS_X) // SUBPIXELS, word(ram, BOSS_Y) // SUBPIXELS


def wake_boss(ram: bytearray) -> None:
    set_word(ram, BOSS_X, HOME[0] * SUBPIXELS)
    set_word(ram, BOSS_Y, HOME[1] * SUBPIXELS)
    ram[BOSS_HP], ram[BOSS_MODE], ram[BOSS_TIMER], ram[BOSS_INVULNERABLE] = MAX_HP, ROAM, 0, 0
    set_word(ram, BOSS_PATH, 0)
    ram[BOSS_SPAWN] = SPAWN_FRAMES[0]


def vulnerable(ram: Memory) -> bool:
    return ram[BOSS_MODE] == FEED and not ram[BOSS_INVULNERABLE]


def glide(ram: bytearray, goal: tuple[int, int], speed: int) -> bool:
    x, y = word(ram, BOSS_X), word(ram, BOSS_Y)
    goal_x, goal_y = goal[0] * SUBPIXELS, goal[1] * SUBPIXELS
    x += max(-speed, min(speed, goal_x - x))
    y += max(-speed, min(speed, goal_y - y))
    set_word(ram, BOSS_X, x)
    set_word(ram, BOSS_Y, y)
    return abs(goal_x - x) <= ARRIVED * SUBPIXELS and abs(goal_y - y) <= ARRIVED * SUBPIXELS


def feeding_spot(room: Room, index: int) -> tuple[int, int]:
    x, y = cell_center(room.braziers[index])
    return x, y - FEED_LIFT


def first_lit(ram: Memory) -> int | None:
    lit = word(ram, LIT)
    return next((index for index in range(16) if lit >> index & 1), None)


def roam(ram: bytearray, room: Room, stage: int) -> None:
    set_word(ram, BOSS_PATH, word(ram, BOSS_PATH) + 1)
    glide(ram, roam_point(word(ram, BOSS_PATH)), ROAM_SPEED[stage])
    target = first_lit(ram)
    if target is not None:
        ram[BOSS_MODE], ram[BOSS_TARGET] = SEEK, target


def seek(ram: bytearray, room: Room, stage: int) -> None:
    if glide(ram, feeding_spot(room, ram[BOSS_TARGET]), SEEK_SPEED[stage]):
        ram[BOSS_MODE], ram[BOSS_TIMER] = FEED, FEED_FRAMES[stage]


def feed(ram: bytearray) -> None:
    ram[BOSS_TIMER] -= 1
    if ram[BOSS_TIMER]:
        return
    set_word(ram, LIT, word(ram, LIT) & ~(1 << ram[BOSS_TARGET]))
    ram[BOSS_MODE] = ROAM
    burst(ram, *boss_center(ram), SPARK, 8)


def spawn(ram: bytearray, stage: int) -> None:
    ram[BOSS_SPAWN] -= 1
    if ram[BOSS_SPAWN]:
        return
    ram[BOSS_SPAWN] = SPAWN_FRAMES[stage]
    free = [base for base in SLOTS if not ram[base + MOTH_ALIVE]]
    if len(living(ram)) < MOTH_LIMIT[stage] and free:
        add_moth(ram, free[0], *boss_center(ram), word(ram, BOSS_PATH))


def defeated(ram: bytearray) -> None:
    for base in living(ram):
        ram[base + MOTH_ALIVE] = 0
    cue(ram, DEFEAT, DEFEAT_FRAMES)
    shake(ram, DEFEAT_SHAKE)


def strike(ram: bytearray, damage: int) -> None:
    x, y = boss_center(ram)
    if not vulnerable(ram):
        burst(ram, x, y, GLINT, 6)
        signal(ram, TINK)
        return
    ram[BOSS_HP] = max(0, ram[BOSS_HP] - damage)
    ram[BOSS_INVULNERABLE] = HIT_SHIELD
    burst(ram, x, y, SPARK, 10)
    shake(ram, 8)
    signal(ram, BOSS_HIT)
    feat(ram, x, y - 16, HIT_POINTS * damage)
    if not ram[BOSS_HP]:
        defeated(ram)


def touching(ram: Memory, point: tuple[int, int], margin: int) -> bool:
    x, y = boss_center(ram)
    return abs(point[0] - x) < HALF_WIDTH + margin and abs(point[1] - y) < HALF_HEIGHT + margin


def contacts(ram: bytearray) -> None:
    if ram[WISP_FLYING] and touching(ram, wisp_center(ram), 2):
        damage = 2 if ram[WISP_FIRE] else 1
        strike(ram, damage)
        fizzle(ram)
        return
    hero = hero_center(ram)
    if ram[BLINK_GLOW] and touching(ram, hero, BURST_REACH) and vulnerable(ram):
        strike(ram, 1)
    elif touching(ram, hero, 0) and not shielded(ram):
        hurt(ram, *boss_center(ram))


def update_boss(ram: bytearray, room: Room) -> None:
    stage = phase(ram[BOSS_HP])
    ram[BOSS_INVULNERABLE] = max(0, ram[BOSS_INVULNERABLE] - 1)
    mode = ram[BOSS_MODE]
    if mode == ROAM:
        roam(ram, room, stage)
    elif mode == SEEK:
        seek(ram, room, stage)
    else:
        feed(ram)
    spawn(ram, stage)
    contacts(ram)
