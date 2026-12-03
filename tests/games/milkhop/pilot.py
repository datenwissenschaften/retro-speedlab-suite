import heapq
from dataclasses import dataclass

from retrospeedlab.games.milkhop import cartridge
from retrospeedlab.games.milkhop.codes import CLEAR, FINALE, PLAY
from retrospeedlab.games.milkhop.girl import girl_px
from retrospeedlab.games.milkhop.layout import AIRBORNE, DELIVERED_COUNT, GIRL_ROW, LANDING, MODE, WINDUP_LEFT
from retrospeedlab.games.milkhop.stage import order_column, order_row
from retrospeedlab.games.milkhop.tuning import TILE
from retrospeedlab.games.shared.pad import buttons_of

PRESSES = ("UP", "DOWN", "LEFT", "RIGHT", "A+UP", "A+DOWN", "A+LEFT", "A+RIGHT", "")
FRAMES_PER_ROW = 10
PIXELS_PER_FRAME = 3
SETTLE_LIMIT = 40
BUTTONS = {names: buttons_of(names) for names in PRESSES}


@dataclass(slots=True, frozen=True)
class Edge:
    parent: int
    presses: tuple[str, ...]


def ready(ram: bytearray) -> bool:
    return ram[MODE] == PLAY and not ram[AIRBORNE] and not ram[WINDUP_LEFT] and ram[LANDING] <= 1


def arrived(ram: bytearray, deliveries: int) -> bool:
    return ram[DELIVERED_COUNT] > deliveries or ram[MODE] in (CLEAR, FINALE)


def run(ram: bytearray, names: str, deliveries: int) -> tuple[str, ...] | None:
    presses = [names]
    cartridge.step(ram, BUTTONS[names])
    while not arrived(ram, deliveries) and not ready(ram):
        if ram[MODE] != PLAY or len(presses) > SETTLE_LIMIT:
            return None
        cartridge.step(ram, BUTTONS[""])
        presses.append("")
    return tuple(presses)


def estimate(ram: bytearray) -> int:
    across = abs(girl_px(ram) - order_column(ram) * TILE) // PIXELS_PER_FRAME
    return abs(ram[GIRL_ROW] - order_row(ram)) * FRAMES_PER_ROW + across


def unwind(edges: list[Edge], index: int) -> list[str]:
    presses: list[str] = []
    while index:
        presses[:0] = edges[index].presses
        index = edges[index].parent
    return presses


def deliver_next(ram: bytearray, limit: int) -> list[str] | None:
    deliveries = ram[DELIVERED_COUNT]
    edges, seen = [Edge(0, ())], set[tuple[int, int, int, int]]()
    frontier = [(estimate(ram), 0, 0, bytes(ram))]
    while frontier:
        _, frames, index, state = heapq.heappop(frontier)
        for names in PRESSES:
            child = bytearray(state)
            presses = run(child, names, deliveries)
            if presses is None:
                continue
            edges.append(Edge(index, presses))
            if arrived(child, deliveries):
                ram[:] = child
                return unwind(edges, len(edges) - 1)
            spent = frames + len(presses)
            key = (spent, child[GIRL_ROW], girl_px(child) // 2, child[LANDING])
            if spent > limit or key in seen:
                continue
            seen.add(key)
            heapq.heappush(frontier, (spent + estimate(child), spent, len(edges) - 1, bytes(child)))
    return None
