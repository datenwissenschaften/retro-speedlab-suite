from retrospeedlab.games.shared.pad import LEFT, RIGHT, UP, A, B
from retrospeedlab.games.shared.ram import set_byte, signed_byte
from retrospeedlab.games.sluicewell.codes import PLUNGE, PLUNGING, SHIFT, TURN
from retrospeedlab.games.sluicewell.effects import signal
from retrospeedlab.games.sluicewell.layout import ACTIVE, BUFFER_DROP, BUFFER_SHIFT, BUFFER_TURN, SHIFT_HELD
from retrospeedlab.games.sluicewell.piece import try_move, try_turn
from retrospeedlab.games.sluicewell.stones import TURNS
from retrospeedlab.games.sluicewell.tuning import BYTE_LIMIT, SHIFT_DELAY, SHIFT_LIMIT, SHIFT_REPEAT

SIDEWAYS = LEFT | RIGHT
TURN_DELTAS = ((), (1,), (1, 1), (-1,))


def heading(buttons: int) -> int:
    if buttons & SIDEWAYS == LEFT:
        return -1
    if buttons & SIDEWAYS == RIGHT:
        return 1
    return 0


def shift_step(ram: bytearray, held: int, pressed: int) -> int:
    if heading(pressed):
        ram[SHIFT_HELD] = 0
        return heading(pressed)
    if not heading(held):
        ram[SHIFT_HELD] = 0
        return 0
    ram[SHIFT_HELD] = min(BYTE_LIMIT, ram[SHIFT_HELD] + 1)
    repeating = ram[SHIFT_HELD] >= SHIFT_DELAY and (ram[SHIFT_HELD] - SHIFT_DELAY) % SHIFT_REPEAT == 0
    return heading(held) if repeating else 0


def turn_stone(ram: bytearray, delta: int) -> None:
    if try_turn(ram, delta):
        signal(ram, TURN)


def shift_stone(ram: bytearray, direction: int) -> bool:
    moved = try_move(ram, direction, 0)
    if moved:
        signal(ram, SHIFT)
    return moved


def steer(ram: bytearray, held: int, pressed: int) -> None:
    if pressed & A:
        turn_stone(ram, 1)
    if pressed & B:
        turn_stone(ram, -1)
    direction = shift_step(ram, held, pressed)
    if direction:
        shift_stone(ram, direction)
    if pressed & UP:
        ram[ACTIVE] = PLUNGING
        signal(ram, PLUNGE)


def buffer_inputs(ram: bytearray, held: int, pressed: int) -> None:
    shift_step(ram, held, pressed)
    if ram[BUFFER_DROP]:
        return
    turns = bool(pressed & A) - bool(pressed & B)
    ram[BUFFER_TURN] = (ram[BUFFER_TURN] + turns) % TURNS
    shift = max(-SHIFT_LIMIT, min(SHIFT_LIMIT, signed_byte(ram, BUFFER_SHIFT) + heading(pressed)))
    set_byte(ram, BUFFER_SHIFT, shift)
    ram[BUFFER_DROP] = int(bool(pressed & UP))


def apply_buffer(ram: bytearray) -> None:
    for delta in TURN_DELTAS[ram[BUFFER_TURN] % TURNS]:
        turn_stone(ram, delta)
    shift = signed_byte(ram, BUFFER_SHIFT)
    for _ in range(abs(shift)):
        if not shift_stone(ram, 1 if shift > 0 else -1):
            break
    if ram[BUFFER_DROP]:
        ram[ACTIVE] = PLUNGING
    ram[BUFFER_TURN], ram[BUFFER_SHIFT], ram[BUFFER_DROP] = 0, 0, 0
