from collections.abc import Callable

from retrospeedlab.games.hushbeat import cartridge
from retrospeedlab.games.hushbeat.codes import EAST, NO_MOVE, NORTH, PLAY, SOUTH, WEST
from retrospeedlab.games.hushbeat.layout import BEAT_LENGTH, BEAT_PHASE, HERO_CELL, MODE, ROOM_BEAT, ROOM_LOOT
from retrospeedlab.games.hushbeat.rules import dashing, heading, locked_cells, resolve
from retrospeedlab.games.hushbeat.stage import current_room
from retrospeedlab.games.hushbeat.watch import watching
from retrospeedlab.games.shared.pad import buttons_of
from retrospeedlab.games.shared.ram import word
from tests.games.hushbeat.solver import MOVES, solve

DIRECTION_NAMES = {EAST: "RIGHT", WEST: "LEFT", NORTH: "UP", SOUTH: "DOWN"}

Pilot = Callable[[bytearray], str]


def booted(unlocked: bool) -> bytearray:
    ram = bytearray(cartridge.RAM_SIZE)
    cartridge.reset(ram, unlocked)
    return ram


def press(ram: bytearray, names: str, frames: int) -> None:
    for _ in range(frames):
        cartridge.step(ram, buttons_of(names))


def endless_run(wait: int) -> bytearray:
    ram = booted(True)
    press(ram, "", wait)
    press(ram, "SELECT", 1)
    return ram


def press_names(move: int) -> str:
    if move == NO_MOVE:
        return ""
    name = DIRECTION_NAMES[heading(move)]
    return f"A+{name}" if dashing(move) else name


def before_beat(ram: bytearray) -> bool:
    return ram[MODE] == PLAY and ram[BEAT_PHASE] + 1 == ram[BEAT_LENGTH]


def planned(ram: bytearray) -> str:
    if not before_beat(ram):
        return ""
    moves = solve(current_room(ram))
    beat = word(ram, ROOM_BEAT) + 1
    return press_names(moves[beat - 1]) if beat <= len(moves) else ""


def reckless(ram: bytearray) -> str:
    if not before_beat(ram):
        return ""
    room, beat, taken = current_room(ram), word(ram, ROOM_BEAT) + 1, word(ram, ROOM_LOOT)
    now, before = watching(room, taken.bit_count(), beat), watching(room, taken.bit_count(), beat - 1)
    for move in (move for move in MOVES if not dashing(move)):
        if resolve(room, now, before, ram[HERO_CELL], move, locked_cells(room, taken)).caught:
            return press_names(move)
    return planned(ram)


def fly(ram: bytearray, pilot: Pilot, done: Callable[[bytearray], bool], limit: int) -> list[str]:
    presses: list[str] = []
    while not done(ram):
        if len(presses) >= limit:
            raise RuntimeError(f"The pilot gave up after {limit} frames")
        presses.append(pilot(ram))
        cartridge.step(ram, buttons_of(presses[-1]))
    return presses
