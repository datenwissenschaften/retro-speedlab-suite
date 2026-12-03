from retrospeedlab.games.drumfort.assault import call_wave, stage_of
from retrospeedlab.games.drumfort.cast import DEFENDERS
from retrospeedlab.games.drumfort.codes import DENIED, DUST, PICKED, PLANTED
from retrospeedlab.games.drumfort.drum import post, turn_drum, turning
from retrospeedlab.games.drumfort.effects import add_cogs, signal, spark
from retrospeedlab.games.drumfort.grid import COLUMNS, LANES, column_center, lane_foot
from retrospeedlab.games.drumfort.layout import (
    CARD,
    COGS,
    CURSOR_COLUMN,
    CURSOR_LANE,
    DEFENDER_HP,
    DEFENDER_KIND,
    DEFENDER_TIMER,
    DENY,
    GARRISON_SIZE,
    REPEAT,
)
from retrospeedlab.games.drumfort.tuning import DENY_FRAMES, REPEAT_DELAY, REPEAT_EVERY
from retrospeedlab.games.shared.pad import DOWN, LEFT, RIGHT, SELECT, START, UP, A, B
from retrospeedlab.games.shared.ram import set_word, word

STEERING = UP | DOWN | LEFT | RIGHT
STEPS = ((UP, -1, 0), (DOWN, 1, 0), (LEFT, 0, -1), (RIGHT, 0, 1))
REPEAT_TOP = 255


def deny(ram: bytearray) -> None:
    ram[DENY] = DENY_FRAMES
    signal(ram, DENIED)


def repeating(ram: bytearray, held: int) -> bool:
    ram[REPEAT] = min(REPEAT_TOP, ram[REPEAT] + 1) if held & STEERING else 0
    return ram[REPEAT] >= REPEAT_DELAY and (ram[REPEAT] - REPEAT_DELAY) % REPEAT_EVERY == 0


def steer(ram: bytearray, held: int, pressed: int) -> None:
    repeat = repeating(ram, held)
    for bit, lanes, columns in STEPS:
        if pressed & bit or (repeat and held & bit):
            ram[CURSOR_LANE] = max(0, min(LANES - 1, ram[CURSOR_LANE] + lanes))
            ram[CURSOR_COLUMN] = max(0, min(COLUMNS - 1, ram[CURSOR_COLUMN] + columns))


def selected_kind(ram: bytearray) -> int:
    return stage_of(ram).cards[ram[CARD]]


def plant(ram: bytearray) -> None:
    kind = selected_kind(ram)
    spec = DEFENDERS[kind]
    lane, column = ram[CURSOR_LANE], ram[CURSOR_COLUMN]
    base = post(ram, lane, column)
    if turning(ram) or ram[base + DEFENDER_KIND] or word(ram, COGS) < spec.cost:
        deny(ram)
        return
    add_cogs(ram, -spec.cost)
    ram[base : base + GARRISON_SIZE] = bytes(GARRISON_SIZE)
    ram[base + DEFENDER_KIND], ram[base + DEFENDER_TIMER] = kind, spec.first
    set_word(ram, base + DEFENDER_HP, spec.hp)
    spark(ram, column_center(column), lane_foot(lane), DUST)
    signal(ram, PLANTED)


def pick_next(ram: bytearray) -> None:
    ram[CARD] = (ram[CARD] + 1) % len(stage_of(ram).cards)
    signal(ram, PICKED)


def update_controls(ram: bytearray, held: int, pressed: int) -> None:
    ram[DENY] = max(0, ram[DENY] - 1)
    if held & B:
        ram[REPEAT] = 0
        if pressed & (UP | DOWN) and not turning(ram):
            turn_drum(ram, bool(pressed & UP))
    else:
        steer(ram, held, pressed)
    if pressed & SELECT:
        pick_next(ram)
    if pressed & A:
        plant(ram)
    if pressed & START and not call_wave(ram):
        deny(ram)
