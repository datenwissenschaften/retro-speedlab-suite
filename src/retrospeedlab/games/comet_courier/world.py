from retrospeedlab.games.comet_courier.boss import spawn_boss, update_boss
from retrospeedlab.games.comet_courier.endless import endless_stage
from retrospeedlab.games.comet_courier.foes import spawn_foes, update_foes
from retrospeedlab.games.comet_courier.layout import (
    BOSS_STATE,
    BOSS_STATE_END,
    CAMERA_X,
    CHECKPOINT,
    COMBO,
    COMBO_TIMER,
    ENDLESS,
    ENDLESS_CLEARED,
    ENDLESS_SEED,
    FURTHEST_X,
    HEALTH,
    LEVEL,
    PLAYER_STATE,
    PLAYER_STATE_END,
    STAGE_STATE,
    STAGE_STATE_END,
)
from retrospeedlab.games.comet_courier.motion import fall, move_horizontally, move_vertically, settle, steer
from retrospeedlab.games.comet_courier.pip import load_pip, store_pip
from retrospeedlab.games.comet_courier.player import update_player
from retrospeedlab.games.comet_courier.shots import update_shots
from retrospeedlab.games.comet_courier.stages import STAGES, Stage
from retrospeedlab.games.comet_courier.tuning import (
    CAMERA_LEAD,
    CAMERA_STEP,
    MAX_HEALTH,
    PLAYER_HEIGHT,
    SCREEN_WIDTH,
    SPRITE_OFFSET_X,
    TILE,
)
from retrospeedlab.games.shared.ram import set_word, word

CAMERA_LOOKAHEAD = 24


def stage_of(ram: bytes | bytearray) -> Stage:
    if ram[ENDLESS]:
        return endless_stage(word(ram, ENDLESS_SEED), word(ram, ENDLESS_CLEARED))
    if ram[LEVEL] >= len(STAGES):
        raise ValueError(f"Level {ram[LEVEL]} does not exist; Pip Express has {len(STAGES)} levels")
    return STAGES[ram[LEVEL]]


def camera_limit(stage: Stage) -> int:
    return max(0, stage.width * TILE - SCREEN_WIDTH)


def camera_target(stage: Stage, left: int, direction: int) -> int:
    return max(0, min(camera_limit(stage), left - CAMERA_LEAD + direction * CAMERA_LOOKAHEAD))


def follow(ram: bytearray, stage: Stage, left: int, direction: int) -> None:
    camera = word(ram, CAMERA_X)
    target = camera_target(stage, left, direction)
    set_word(ram, CAMERA_X, camera + max(-CAMERA_STEP, min(CAMERA_STEP, target - camera)))


def enter_stage(ram: bytearray, stage: Stage, at_checkpoint: bool) -> None:
    for first, end in ((STAGE_STATE, STAGE_STATE_END), (BOSS_STATE, BOSS_STATE_END), (PLAYER_STATE, PLAYER_STATE_END)):
        ram[first:end] = bytes(end - first)
    ram[COMBO] = ram[COMBO_TIMER] = 0
    spawn_foes(ram, stage)
    spawn_boss(ram, stage)
    column, row = stage.checkpoint if at_checkpoint and stage.checkpoint is not None else stage.start
    pip = load_pip(ram)
    pip.place(column * TILE + SPRITE_OFFSET_X, (row + 1) * TILE - PLAYER_HEIGHT)
    pip.dash_ready = 1
    store_pip(ram, pip)
    ram[HEALTH] = MAX_HEALTH
    set_word(ram, CAMERA_X, camera_target(stage, pip.left, 1))


def begin_stage(ram: bytearray, stage: Stage) -> None:
    ram[CHECKPOINT] = 0
    set_word(ram, FURTHEST_X, 0)
    enter_stage(ram, stage, False)


def update_world(ram: bytearray, stage: Stage, held: int, pressed: int, frame: int) -> None:
    pip = load_pip(ram)
    update_player(ram, stage, pip, held, pressed, frame)
    camera = word(ram, CAMERA_X)
    update_foes(ram, stage, pip, camera)
    update_shots(ram, stage, pip, camera)
    update_boss(ram, stage, pip)
    store_pip(ram, pip)
    follow(ram, stage, pip.left, pip.direction)
    set_word(ram, FURTHEST_X, max(word(ram, FURTHEST_X), pip.left))


def coast(ram: bytearray, stage: Stage) -> None:
    pip = load_pip(ram)
    steer(pip, 0)
    fall(pip, False)
    move_horizontally(ram, stage, pip)
    move_vertically(ram, stage, pip)
    settle(ram, stage, pip)
    store_pip(ram, pip)
