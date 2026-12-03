from collections import deque
from dataclasses import dataclass
from pathlib import Path
from typing import Annotated

import numpy as np
import typer
from loguru import logger
from numpy.typing import NDArray

from retrospeedlab.arcade.route_finder import press_names
from retrospeedlab.games.counterfall import cartridge
from retrospeedlab.games.counterfall.codes import BELTS, CLEAR, DYING, EAST, NEXT_AREA, PLATE, SOUTH, SPIKES, WALL, WEST
from retrospeedlab.games.counterfall.grid import Room
from retrospeedlab.games.counterfall.layout import (
    AREA,
    GATE_OPEN,
    GLASS_BROKEN,
    GLASS_BYTES,
    GRAVITY,
    GROUNDED,
    HERO_VX,
    HERO_VY,
    MODE,
    PLATES,
    ROOM,
    ROOM_CLOCK,
    ROOMS_SEEN,
    WEIGHT_SIZE,
    WEIGHT_SLOTS,
    WEIGHT_Y,
    WEIGHTS,
)
from retrospeedlab.games.counterfall.solids import hero_pixel
from retrospeedlab.games.counterfall.tuning import COLUMNS, HERO_HEIGHT, HERO_WIDTH, ROWS, TILE
from retrospeedlab.games.counterfall.world_map import ROOMS, in_boss_room
from retrospeedlab.games.shared.pad import buttons_of
from retrospeedlab.games.shared.ram import signed_word, word
from retrospeedlab.games.speedrun.counterfall import ACTION_TABLE
from retrospeedlab.games.speedrun.routes import compressed, format_route, load_route, route_frames

PLATE_BONUS = 40
GLASS_BONUS = 4
POSITION_CELL = 2
SPEED_CELL = 4
FALL_CELL = 8
WEIGHT_CELL = 64
CLOCK_CELL = 8
CLOCK_PHASES = 16
START_SLOT = 3
STEP_LIMIT = 900
UNREACHED = ROWS * COLUMNS
WIDENING = (1, 4, 16)
BARRIERS = SPIKES | BELTS | {WALL, PLATE}
MOVES = [action for action in ACTION_TABLE if not action[:, START_SLOT].any()]
Cell = tuple[int, int]

app = typer.Typer()


@dataclass(slots=True)
class Node:
    ram: bytearray
    presses: list[str]


def edge_cells(edge: int) -> list[Cell]:
    if edge in (EAST, WEST):
        column = COLUMNS - 1 if edge == EAST else 0
        return [(row, column) for row in range(ROWS)]
    row = ROWS - 1 if edge == SOUTH else 0
    return [(row, column) for column in range(COLUMNS)]


def distances(room: Room, index: int) -> dict[Cell, int]:
    open_cells = {(row, column) for row in range(ROWS) for column in range(COLUMNS)}
    open_cells = {cell for cell in open_cells if room.tiles[cell[0] * COLUMNS + cell[1]] not in BARRIERS}
    edges = [edge for edge, target in room.exits.items() if target == NEXT_AREA or target > index]
    queue = deque(cell for edge in edges for cell in edge_cells(edge) if cell in open_cells)
    found = dict.fromkeys(queue, 0)
    while queue:
        row, column = queue.popleft()
        for near in ((row + 1, column), (row - 1, column), (row, column + 1), (row, column - 1)):
            if near in open_cells and near not in found:
                found[near] = found[(row, column)] + 1
                queue.append(near)
    return found


def hero_cell(ram: bytearray) -> Cell:
    x, y = hero_pixel(ram)
    row = max(0, min(ROWS - 1, (y + HERO_HEIGHT // 2) // TILE))
    return row, max(0, min(COLUMNS - 1, (x + HERO_WIDTH // 2) // TILE))


def score(ram: bytearray, field: dict[Cell, int]) -> int:
    glass = sum(bin(value).count("1") for value in ram[GLASS_BROKEN : GLASS_BROKEN + GLASS_BYTES])
    feats = bin(ram[PLATES]).count("1") * PLATE_BONUS + glass * GLASS_BONUS
    return feats - field.get(hero_cell(ram), UNREACHED)


def key(ram: bytearray, saws: bool) -> tuple[object, ...]:
    x, y = hero_pixel(ram)
    weights = tuple(
        signed_word(ram, WEIGHTS + slot * WEIGHT_SIZE + WEIGHT_Y) // WEIGHT_CELL for slot in range(WEIGHT_SLOTS)
    )
    return (
        x // POSITION_CELL,
        y // POSITION_CELL,
        ram[GRAVITY],
        ram[GROUNDED],
        signed_word(ram, HERO_VX) // SPEED_CELL,
        signed_word(ram, HERO_VY) // FALL_CELL,
        ram[PLATES],
        ram[GATE_OPEN],
        bytes(ram[GLASS_BROKEN : GLASS_BROKEN + GLASS_BYTES]),
        weights,
        word(ram, ROOM_CLOCK) // CLOCK_CELL % CLOCK_PHASES if saws else 0,
    )


def rooms_seen(ram: bytearray) -> int:
    return bin(word(ram, ROOMS_SEEN)).count("1")


def left_room(ram: bytearray, start: bytearray) -> bool:
    return ram[AREA] != start[AREA] or ram[MODE] == CLEAR or rooms_seen(ram) > rooms_seen(start)


def advance(node: Node, action: NDArray[np.int8], start: bytearray) -> Node | None:
    ram, presses = bytearray(node.ram), list(node.presses)
    for buttons in action:
        cartridge.step(ram, tuple(bool(button) for button in buttons))
        presses.append(press_names(buttons))
        if ram[MODE] == DYING:
            return None
        if left_room(ram, start):
            return Node(ram, presses)
        if ram[ROOM] != start[ROOM]:
            return None
    return Node(ram, presses)


def cross_room(start: bytearray, beam: int) -> list[str]:
    room = ROOMS[start[AREA]][start[ROOM]]
    field = distances(room, start[ROOM])
    frontier, seen = [Node(start, [])], set[tuple[object, ...]]()
    for _ in range(STEP_LIMIT):
        children: list[Node] = []
        for node in frontier:
            for action in MOVES:
                child = advance(node, action, start)
                if child is None:
                    continue
                if left_room(child.ram, start):
                    logger.info(f"{room.name}: {len(child.presses)} frames")
                    return child.presses
                mark = key(child.ram, bool(room.saws))
                if mark not in seen:
                    seen.add(mark)
                    children.append(child)
        if not children:
            raise RuntimeError(f"Every way through {room.name} dies")
        frontier = sorted(children, key=lambda node: score(node.ram, field), reverse=True)[:beam]
    raise RuntimeError(f"No way through {room.name} within {STEP_LIMIT} steps")


def widening(start: bytearray, beam: int) -> list[str]:
    for width in (beam * factor for factor in WIDENING):
        try:
            return cross_room(start, width)
        except RuntimeError as failure:
            logger.warning(f"{failure} with a beam of {width}")
    raise RuntimeError(f"No beam up to {beam * WIDENING[-1]} crosses room {start[ROOM]} of area {start[AREA]}")


def search_area(ram: bytearray, beam: int, presses: list[str], output: Path) -> None:
    area = ram[AREA]
    while ram[AREA] == area and not in_boss_room(ram):
        step = [""] if ram[MODE] == CLEAR else widening(ram, beam)
        for names in step:
            cartridge.step(ram, buttons_of(names))
        presses += step
        output.write_text(format_route(compressed(presses)), encoding="utf-8")


@app.command()
def splice(
    base: Path,
    output: Path,
    beam: int,
    keep: Annotated[list[int], typer.Option()],
    resume: Annotated[list[int], typer.Option()],
) -> None:
    frames = [press_names(np.array(buttons, dtype=np.int8)) for buttons in route_frames(load_route(base))]
    ram = bytearray(cartridge.RAM_SIZE)
    cartridge.reset(ram, False)
    presses: list[str] = []
    for start, end in zip([0, *resume], [*keep, len(frames)], strict=True):
        for names in frames[start:end]:
            cartridge.step(ram, buttons_of(names))
        presses += frames[start:end]
        if end < len(frames):
            search_area(ram, beam, presses, output)
    output.write_text(format_route(compressed(presses)), encoding="utf-8")
    logger.info(f"Saved {output}: {len(presses)} frames, won {cartridge.won(bytes(ram))}")


if __name__ == "__main__":
    app()
