import heapq
from dataclasses import dataclass
from itertools import count
from pathlib import Path

import typer
from loguru import logger

from retrospeedlab.games.hushbeat import cartridge
from retrospeedlab.games.hushbeat.codes import EAST, NO_MOVE, NORTH, PLAY, SOUTH, WEST, WIN
from retrospeedlab.games.hushbeat.layout import (
    BEAT_LENGTH,
    BEAT_PHASE,
    ENTRY_TEMPO,
    HEIST,
    MODE,
    ROOM,
    ROOM_BEAT,
    TIMER,
)
from retrospeedlab.games.hushbeat.rules import dashing, heading, locked_cells, loot_bit, move_code, resolve
from retrospeedlab.games.hushbeat.tuning import BEAT_LADDER, BEATS_PER_BAR, DASH_COOLDOWN, TOP_TEMPO
from retrospeedlab.games.hushbeat.watch import watching
from retrospeedlab.games.hushbeat.world_map import ROOMS
from retrospeedlab.games.shared.pad import buttons_of
from retrospeedlab.games.shared.ram import triple, word
from retrospeedlab.games.speedrun.routes import compressed, format_route

MAX_BEATS = 160
FUTURE_BEATS = 24
FRAME_LIMIT = 60 * 60 * 12
UNREACHED = 1 << 30
DIRECTION_NAMES = {EAST: "RIGHT", WEST: "LEFT", NORTH: "UP", SOUTH: "DOWN"}
MOVES = (NO_MOVE, *(move_code(d, False) for d in DIRECTION_NAMES), *(move_code(d, True) for d in DIRECTION_NAMES))

app = typer.Typer()


@dataclass(slots=True, frozen=True)
class State:
    cell: int
    beat: int
    tempo: int
    pending: int
    taken: int
    dash_wait: int


@dataclass(slots=True, frozen=True)
class Plan:
    moves: dict[int, int]
    beats: int
    taken: int


def advance(heist: int, room_index: int, state: State, move: int) -> State | None:
    room = ROOMS[heist][room_index]
    beat = state.beat + 1
    tempo = state.pending if beat % BEATS_PER_BAR == 0 else state.tempo
    dash_wait = max(0, state.dash_wait - 1)
    if dashing(move) and dash_wait:
        return None
    caught_count = state.taken.bit_count()
    now = watching(room, caught_count, beat)
    before = watching(room, caught_count, beat - 1)
    outcome = resolve(room, now, before, state.cell, move, locked_cells(room, state.taken))
    if outcome.caught or outcome.bumped or (dashing(move) and len(outcome.path) < 2):
        return None
    taken, pending = state.taken, state.pending
    for cell in outcome.path:
        if cell in room.loot and not taken & loot_bit(room, cell):
            taken |= loot_bit(room, cell)
            pending = min(TOP_TEMPO, pending + 1)
    if len(outcome.path) > 1:
        dash_wait = DASH_COOLDOWN
    return State(outcome.end, beat, tempo, pending, taken, dash_wait)


def finish_cost(state: State, last: bool, rooms_left: int) -> int:
    if last:
        return 0
    wait = (BEATS_PER_BAR - state.beat % BEATS_PER_BAR) * BEAT_LADDER[state.tempo]
    return wait + rooms_left * FUTURE_BEATS * BEAT_LADDER[state.pending]


def key_of(heist: int, room_index: int, state: State) -> tuple[int, ...]:
    room = ROOMS[heist][room_index]
    period = room.casts[min(state.taken.bit_count(), len(room.casts) - 1)].period
    return state.cell, state.beat % period, state.tempo, state.pending, state.taken, state.dash_wait


def solve(heist: int, room_index: int, entry_tempo: int) -> Plan:
    room = ROOMS[heist][room_index]
    rooms_left = len(ROOMS[heist]) - room_index - 1
    last = rooms_left == 0
    start = State(room.start, 0, entry_tempo, entry_tempo, 0, 0)
    tiebreak = count()
    heap: list[tuple[int, int, bool, State]] = [(0, next(tiebreak), False, start)]
    parents: dict[State, tuple[State, int]] = {}
    best: dict[State, int] = {start: 0}
    done: set[tuple[int, ...]] = set()
    while heap:
        _, _, finished, state = heapq.heappop(heap)
        if finished:
            return reconstruct(parents, state)
        key = key_of(heist, room_index, state)
        if key in done or state.beat >= MAX_BEATS:
            continue
        done.add(key)
        for move in MOVES:
            following = advance(heist, room_index, state, move)
            spent = best[state] + BEAT_LADDER[state.tempo]
            if following is None or spent >= best.get(following, UNREACHED):
                continue
            parents[following], best[following] = (state, move), spent
            exited = following.cell == room.exit
            total = spent + finish_cost(following, last, rooms_left) if exited else spent
            heapq.heappush(heap, (total, next(tiebreak), exited, following))
    raise RuntimeError(f"No way through {room.name}")


def reconstruct(parents: dict[State, tuple[State, int]], state: State) -> Plan:
    moves: dict[int, int] = {}
    end = state
    while state in parents:
        state, move = parents[state]
        if move != NO_MOVE:
            moves[state.beat + 1] = move
    return Plan(moves, end.beat, end.taken)


def press_names(move: int) -> str:
    name = DIRECTION_NAMES[heading(move)]
    return f"A+{name}" if dashing(move) else name


def pilot() -> list[str]:
    ram = bytearray(cartridge.RAM_SIZE)
    cartridge.reset(ram, False)
    presses: list[str] = ["START", "A"]
    cartridge.step(ram, buttons_of("START"))
    cartridge.step(ram, buttons_of("A"))
    plans: dict[tuple[int, int], Plan] = {}
    while ram[MODE] != WIN and len(presses) < FRAME_LIMIT:
        names = ""
        if ram[MODE] == PLAY:
            spot = (ram[HEIST], ram[ROOM])
            if spot not in plans:
                plans[spot] = solve(*spot, ram[ENTRY_TEMPO])
                logger.info(f"{ROOMS[spot[0]][spot[1]].name}: {plans[spot].beats} beats, loot {plans[spot].taken:b}")
            if ram[BEAT_PHASE] + 1 == ram[BEAT_LENGTH]:
                move = plans[spot].moves.get(word(ram, ROOM_BEAT) + 1, NO_MOVE)
                names = press_names(move) if move else ""
        presses.append(names)
        cartridge.step(ram, buttons_of(names))
    if ram[MODE] != WIN:
        raise RuntimeError("The pilot never reached the win screen")
    logger.info(f"Won in {triple(ram, TIMER)} frames")
    return presses


@app.command()
def write(output: Path) -> None:
    output.write_text(format_route(compressed(pilot())), encoding="utf-8")
    logger.info(f"Wrote {output}")


if __name__ == "__main__":
    app()
