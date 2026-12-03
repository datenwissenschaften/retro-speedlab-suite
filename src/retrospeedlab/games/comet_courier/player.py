from retrospeedlab.games.comet_courier.codes import BLAZE, CHECKPOINT, CLEAR, FLAME, GEM, MUSIC, ONE_UP, STAR
from retrospeedlab.games.comet_courier.effects import add_score, signal, spark
from retrospeedlab.games.comet_courier.harm import die, hurt
from retrospeedlab.games.comet_courier.layout import CHECKPOINT as CHECKPOINT_REACHED
from retrospeedlab.games.comet_courier.layout import GEM_COUNT, GEMS_TAKEN, LIVES, MODE, MODE_TIMER
from retrospeedlab.games.comet_courier.motion import (
    dash_frame,
    fall,
    move_horizontally,
    move_vertically,
    settle,
    start_dash,
    steer,
    try_jump,
)
from retrospeedlab.games.comet_courier.pip import Pip
from retrospeedlab.games.comet_courier.stages import Stage
from retrospeedlab.games.comet_courier.terrain import gem_taken, gem_tiles, raise_flag, spiked
from retrospeedlab.games.comet_courier.tuning import (
    BLAZE_HEAT,
    CLEAR_FRAMES,
    CLEAR_SCORE,
    GEM_SCORE,
    GEMS_PER_LIFE,
    HEAT_GAIN,
    HEAT_LOSS,
    HEAT_MAX,
    JUMP_BUFFER_FRAMES,
    RUN_SPEED,
    TILE,
    VIEW_HEIGHT,
)
from retrospeedlab.games.shared.pad import DOWN, LEFT, RIGHT, UP, A, B

LIFE_LIMIT = 9
FLAME_EVERY = 3
SPIKE_INSET = 2
GOAL_REACH = 4


def control(ram: bytearray, pip: Pip, held: int, pressed: int) -> None:
    pip.invulnerable = max(0, pip.invulnerable - 1)
    pip.jump_buffer = JUMP_BUFFER_FRAMES if pressed & A else max(0, pip.jump_buffer - 1)
    pip.coyote = max(0, pip.coyote - 1)
    direction = bool(held & RIGHT) - bool(held & LEFT)
    if pressed & B and pip.dash_ready and not pip.dash_timer:
        start_dash(ram, pip, direction, bool(held & DOWN) - bool(held & UP))
    if pip.dash_timer:
        dash_frame(pip)
    else:
        steer(pip, direction)
        fall(pip, bool(held & A))
    try_jump(ram, pip)


def move(ram: bytearray, stage: Stage, pip: Pip) -> bool:
    bonked = move_horizontally(ram, stage, pip)
    move_vertically(ram, stage, pip)
    settle(ram, stage, pip)
    return bonked


def warm(ram: bytearray, pip: Pip, bonked: bool, frame: int) -> None:
    was_blazing = pip.blazing
    fast = abs(pip.vx) > RUN_SPEED or pip.dash_timer > 0
    pip.heat = 0 if bonked else min(HEAT_MAX, pip.heat + HEAT_GAIN) if fast else max(0, pip.heat - HEAT_LOSS)
    if pip.blazing and not was_blazing:
        signal(ram, BLAZE)
    if pip.heat >= BLAZE_HEAT and frame % FLAME_EVERY == 0:
        spark(ram, pip.left - 4 * pip.direction, pip.top + 2, FLAME)


def collect(ram: bytearray, stage: Stage, pip: Pip) -> None:
    for gem in gem_tiles(stage, pip.left, pip.top, pip.right, pip.bottom):
        if gem_taken(ram, gem):
            continue
        raise_flag(ram, GEMS_TAKEN, gem)
        add_score(ram, GEM_SCORE)
        signal(ram, GEM)
        spark(ram, pip.left, pip.top, STAR)
        ram[GEM_COUNT] += 1
        if ram[GEM_COUNT] >= GEMS_PER_LIFE:
            ram[GEM_COUNT] = 0
            ram[LIVES] = min(LIFE_LIMIT, ram[LIVES] + 1)
            signal(ram, ONE_UP)


def reach(ram: bytearray, stage: Stage, pip: Pip) -> None:
    if stage.checkpoint is not None and not ram[CHECKPOINT_REACHED] and pip.left >= stage.checkpoint[0] * TILE:
        ram[CHECKPOINT_REACHED] = 1
        signal(ram, CHECKPOINT)
    if stage.goal is None:
        return
    if pip.right >= stage.goal[0] * TILE + GOAL_REACH:
        ram[MODE], ram[MODE_TIMER] = CLEAR, CLEAR_FRAMES
        add_score(ram, CLEAR_SCORE)
        signal(ram, MUSIC)


def endanger(ram: bytearray, stage: Stage, pip: Pip) -> None:
    if pip.top >= VIEW_HEIGHT:
        die(ram, pip)
        return
    inner = (pip.left + SPIKE_INSET, pip.top + SPIKE_INSET, pip.right - SPIKE_INSET, pip.bottom)
    if spiked(ram, stage, *inner):
        hurt(ram, pip)


def update_player(ram: bytearray, stage: Stage, pip: Pip, held: int, pressed: int, frame: int) -> None:
    control(ram, pip, held, pressed)
    bonked = move(ram, stage, pip)
    warm(ram, pip, bonked, frame)
    collect(ram, stage, pip)
    reach(ram, stage, pip)
    endanger(ram, stage, pip)
