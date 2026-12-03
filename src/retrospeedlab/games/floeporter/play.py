from retrospeedlab.games.floeporter.board import Step, kind, lock_frames, move, solved
from retrospeedlab.games.floeporter.codes import (
    BLOCKED,
    BUMP,
    CRACK,
    DOCK,
    DOCKED,
    DOWN,
    LEFT,
    MELT,
    MELTED,
    NO_MOVE,
    PUSHED,
    RESTART,
    RIGHT,
    SHARD,
    SLIDE,
    SPARKLE,
    SPRAY,
    STEP,
    THIN,
    TICK,
    UNDO,
    UP,
)
from retrospeedlab.games.floeporter.effects import burst_at, shake, signal
from retrospeedlab.games.floeporter.history import record, rewind
from retrospeedlab.games.floeporter.layout import (
    ANIM_FRAMES,
    ANIM_FROM,
    BUFFER,
    CRATE_FROM,
    CRATE_TO,
    FACING,
    LOCK,
    MOVES,
    PORTER,
    REFUSED,
    RESTART_HOLD,
    THAW,
    UNDOS,
)
from retrospeedlab.games.floeporter.stage import in_endless
from retrospeedlab.games.floeporter.transitions import room_cleared, switch
from retrospeedlab.games.floeporter.tuning import (
    BANNER_FRAMES,
    COUNT_LIMIT,
    MELT_FRAMES,
    MOVE_LIMIT,
    RESTART_FRAMES,
    SHAKE_FRAMES,
    UNDO_FRAMES,
)
from retrospeedlab.games.shared.pad import DOWN as DOWN_BIT
from retrospeedlab.games.shared.pad import LEFT as LEFT_BIT
from retrospeedlab.games.shared.pad import RIGHT as RIGHT_BIT
from retrospeedlab.games.shared.pad import UP as UP_BIT
from retrospeedlab.games.shared.pad import A, B
from retrospeedlab.games.shared.ram import set_word, word

PAD = ((UP_BIT, UP), (DOWN_BIT, DOWN), (LEFT_BIT, LEFT), (RIGHT_BIT, RIGHT))
WARNING_FRAMES = 300
TICK_EVERY = 60


def direction_of(buttons: int) -> int:
    return next((direction for bit, direction in PAD if buttons & bit), NO_MOVE)


def melted(ram: bytearray) -> bool:
    if not in_endless(ram):
        return False
    left = max(0, word(ram, THAW) - 1)
    set_word(ram, THAW, left)
    if left and left <= WARNING_FRAMES and left % TICK_EVERY == 0:
        signal(ram, TICK)
    if left:
        return False
    burst_at(ram, ram[PORTER], SPRAY, 16)
    shake(ram, SHAKE_FRAMES * 2)
    signal(ram, MELTED)
    switch(ram, MELT, MELT_FRAMES)
    return True


def restarting(ram: bytearray, held: int) -> bool:
    if not held & B:
        ram[RESTART_HOLD] = 0
        return False
    ram[RESTART_HOLD] += 1
    if ram[RESTART_HOLD] >= RESTART_FRAMES:
        rewind(ram, 0)
        ram[RESTART_HOLD], ram[LOCK] = 0, UNDO_FRAMES
        burst_at(ram, ram[PORTER], SPARKLE, 8)
        signal(ram, RESTART)
    return True


def undo(ram: bytearray) -> None:
    if not ram[MOVES]:
        signal(ram, BUMP)
        return
    rewind(ram, ram[MOVES] - 1)
    set_word(ram, UNDOS, min(COUNT_LIMIT, word(ram, UNDOS) + 1))
    ram[LOCK] = UNDO_FRAMES
    signal(ram, UNDO)


def animate(ram: bytearray, start: int, step: Step) -> None:
    ram[ANIM_FROM], ram[CRATE_FROM], ram[CRATE_TO] = start, step.crate_from, step.crate_to
    ram[LOCK] = ram[ANIM_FRAMES] = lock_frames(step)


def feedback(ram: bytearray, start: int, step: Step, thin: bool) -> None:
    signal(ram, STEP)
    if step.outcome == PUSHED:
        signal(ram, SLIDE)
        if kind(ram, step.crate_to) == DOCK:
            burst_at(ram, step.crate_to, SPARKLE, 8)
            signal(ram, DOCKED)
    if thin:
        burst_at(ram, start, SHARD, 6)
        burst_at(ram, start, SPRAY, 4)
        shake(ram, SHAKE_FRAMES)
        signal(ram, CRACK)


def walk(ram: bytearray, direction: int, fresh: bool) -> None:
    ram[FACING] = direction
    if ram[MOVES] >= MOVE_LIMIT:
        ram[REFUSED] = BANNER_FRAMES
        signal(ram, BUMP if fresh else 0)
        return
    start = ram[PORTER]
    thin = kind(ram, start) == THIN
    step = move(ram, direction)
    if step.outcome == BLOCKED:
        signal(ram, BUMP if fresh else 0)
        return
    record(ram, direction)
    animate(ram, start, step)
    feedback(ram, start, step, thin)


def update_play(ram: bytearray, held: int, pressed: int) -> None:
    if melted(ram):
        return
    ram[LOCK] = max(0, ram[LOCK] - 1)
    if direction_of(pressed) != NO_MOVE:
        ram[BUFFER] = direction_of(pressed)
    if restarting(ram, held):
        return
    if pressed & A:
        undo(ram)
        return
    if ram[LOCK]:
        return
    if solved(ram):
        room_cleared(ram)
        return
    direction = direction_of(held)
    if direction == NO_MOVE:
        direction = ram[BUFFER]
    ram[BUFFER] = NO_MOVE
    if direction != NO_MOVE:
        walk(ram, direction, direction_of(pressed) == direction)
