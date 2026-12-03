from dataclasses import dataclass

from retrospeedlab.games.counterfall.codes import (
    BELL_POST,
    BELT_LEFT,
    BELT_RIGHT,
    EAST,
    EMPTY,
    GATE,
    GLASS,
    NORTH,
    PLATE,
    SOUTH,
    SPIKE_DOWN,
    SPIKE_LEFT,
    SPIKE_RIGHT,
    SPIKE_UP,
    WALL,
    WEST,
)
from retrospeedlab.games.counterfall.plans import RoomPlan, Saw
from retrospeedlab.games.counterfall.tuning import COLUMNS, HERO_HEIGHT, ROWS, TILE

CODES = {
    ".": EMPTY,
    "S": EMPTY,
    "W": EMPTY,
    "#": WALL,
    "^": SPIKE_UP,
    "v": SPIKE_DOWN,
    ")": SPIKE_RIGHT,
    "(": SPIKE_LEFT,
    "<": BELT_LEFT,
    ">": BELT_RIGHT,
    "G": GATE,
    "P": PLATE,
    "x": GLASS,
    "C": BELL_POST,
}
OPEN_MARKS = frozenset(".SWC")
BALLAST_CELLS = 2
MAX_BALLAST = 8
MAX_GLASS = 32
MAX_PLATES = 8
MAX_BELLS = 16


@dataclass(slots=True, frozen=True)
class Room:
    name: str
    tiles: tuple[int, ...]
    ballast: tuple[tuple[int, int], ...]
    plates: dict[int, int]
    glass: dict[int, int]
    bells: dict[int, int]
    saws: tuple[Saw, ...]
    exits: dict[int, int]
    start: tuple[int, int] | None


def marked(plan: RoomPlan, marks: str) -> list[int]:
    return [
        row * COLUMNS + column
        for row, line in enumerate(plan.rows)
        for column, mark in enumerate(line)
        if mark in marks
    ]


def ballast_corners(plan: RoomPlan) -> tuple[tuple[int, int], ...]:
    claimed: set[int] = set()
    corners: list[tuple[int, int]] = []
    for cell in marked(plan, "W"):
        if cell in claimed:
            continue
        block = {cell + dy * COLUMNS + dx for dy in range(BALLAST_CELLS) for dx in range(BALLAST_CELLS)}
        if any(plan.rows[part // COLUMNS][part % COLUMNS] != "W" for part in block if part // COLUMNS < ROWS):
            raise ValueError(f"Ballast at cell {cell} of {plan.name} is not a 2x2 block")
        claimed |= block
        corners.append((cell % COLUMNS * TILE, cell // COLUMNS * TILE))
    return tuple(corners)


def edge_marks(plan: RoomPlan, edge: int) -> str:
    if edge == WEST:
        return "".join(line[0] for line in plan.rows)
    if edge == EAST:
        return "".join(line[-1] for line in plan.rows)
    return plan.rows[0] if edge == NORTH else plan.rows[-1]


def exit_map(plan: RoomPlan) -> dict[int, int]:
    exits = dict(plan.exits)
    for edge in (EAST, WEST, NORTH, SOUTH):
        opened = any(mark in OPEN_MARKS for mark in edge_marks(plan, edge))
        if opened != (edge in exits):
            raise ValueError(f"Edge {edge} of {plan.name} is {'open' if opened else 'closed'} against its exits")
    return exits


def start_of(plan: RoomPlan) -> tuple[int, int] | None:
    starts = marked(plan, "S")
    if not starts:
        return None
    cell = starts[0]
    return cell % COLUMNS * TILE + 1, (cell // COLUMNS + 1) * TILE - HERO_HEIGHT


def indexed(cells: list[int], limit: int, name: str) -> dict[int, int]:
    if len(cells) > limit:
        raise ValueError(f"{name} holds {len(cells)} of at most {limit}")
    return {cell: index for index, cell in enumerate(cells)}


def compile_room(plan: RoomPlan) -> Room:
    if len(plan.rows) != ROWS or any(len(line) != COLUMNS for line in plan.rows):
        raise ValueError(f"A room is {COLUMNS}x{ROWS} tiles: {plan.name}")
    ballast = ballast_corners(plan)
    if len(ballast) > MAX_BALLAST:
        raise ValueError(f"{plan.name} holds {len(ballast)} weights of at most {MAX_BALLAST}")
    return Room(
        name=plan.name,
        tiles=tuple(CODES[mark] for line in plan.rows for mark in line),
        ballast=ballast,
        plates=indexed(marked(plan, "P"), MAX_PLATES, plan.name),
        glass=indexed(marked(plan, "x"), MAX_GLASS, plan.name),
        bells=indexed(marked(plan, "C"), MAX_BELLS, plan.name),
        saws=plan.saws,
        exits=exit_map(plan),
        start=start_of(plan),
    )


def cell_center(cell: int) -> tuple[int, int]:
    return cell % COLUMNS * TILE + TILE // 2, cell // COLUMNS * TILE + TILE // 2
