from retrospeedlab.games.hushbeat.codes import (
    ALARM,
    BUMP,
    CAGE_BANNER,
    CAUGHT,
    CLOSE,
    CLOSE_POP,
    COIN,
    DASH,
    DUST,
    GLINT,
    HIDDEN_POP,
    LOOT_POP,
    OPEN,
    OPEN_BANNER,
    PRIZE,
    SPARK,
    STEP,
    STEPS,
)
from retrospeedlab.games.hushbeat.effects import banner, burst, cell_center, pop, shake, signal
from retrospeedlab.games.hushbeat.grid import Room, hides, neighbor
from retrospeedlab.games.hushbeat.layout import (
    BUSTS,
    CATCHER,
    CLOSE_CALLS,
    DASH_WAIT,
    DASHED,
    FLASH,
    HEIST,
    HEIST_BUSTS,
    HERO_CELL,
    HERO_FACING,
    HERO_FROM,
    MODE,
    MODE_TIMER,
    MOVE_TIMER,
    PENDING_TEMPO,
    ROOM_BEAT,
    ROOM_LOOT,
    STREAK,
    STRIKES,
    UNLOCK_TIMER,
)
from retrospeedlab.games.hushbeat.rooms import leave_room
from retrospeedlab.games.hushbeat.rules import dashing, every_loot, heading, locked_cells, loot_bit, move_code, resolve
from retrospeedlab.games.hushbeat.stage import current_room, in_endless
from retrospeedlab.games.hushbeat.tuning import (
    CAUGHT_FRAMES,
    COUNT_LIMIT,
    DASH_COOLDOWN,
    SLIDE_FRAMES,
    TOP_TEMPO,
    UNLOCK_FRAMES,
)
from retrospeedlab.games.hushbeat.watch import Watch, spotted, watching
from retrospeedlab.games.shared.ram import Memory, set_word, word

BUST_SHAKE = 12
BUST_FLASH = 10


def watch_now(ram: Memory, back: int) -> Watch:
    taken = word(ram, ROOM_LOOT).bit_count()
    return watching(current_room(ram), taken, max(0, word(ram, ROOM_BEAT) - back))


def bust(ram: bytearray, cell: int) -> None:
    ram[MODE], ram[MODE_TIMER], ram[CATCHER] = CAUGHT, CAUGHT_FRAMES, cell
    set_word(ram, BUSTS, min(COUNT_LIMIT, word(ram, BUSTS) + 1))
    ram[HEIST_BUSTS + ram[HEIST]] = min(0xFF, ram[HEIST_BUSTS + ram[HEIST]] + 1)
    set_word(ram, STREAK, 0)
    ram[FLASH] = BUST_FLASH
    shake(ram, BUST_SHAKE)
    signal(ram, ALARM)
    if in_endless(ram):
        ram[STRIKES] += 1


def pick(ram: bytearray, room: Room, cell: int) -> None:
    taken = word(ram, ROOM_LOOT)
    if cell not in room.loot or taken & loot_bit(room, cell):
        return
    taken |= loot_bit(room, cell)
    set_word(ram, ROOM_LOOT, taken)
    ram[PENDING_TEMPO] = min(TOP_TEMPO, ram[PENDING_TEMPO] + 1)
    pop(ram, LOOT_POP, cell)
    burst(ram, cell_center(cell), GLINT, 10, 8)
    prize = cell == room.prize
    signal(ram, PRIZE if prize else COIN)
    if prize:
        ram[UNLOCK_TIMER] = UNLOCK_FRAMES
        banner(ram, OPEN_BANNER)
        signal(ram, OPEN)
    elif room.caged and taken | loot_bit(room, room.prize) == every_loot(room):
        banner(ram, CAGE_BANNER)
        signal(ram, OPEN)


def near_miss(ram: bytearray, room: Room, watch: Watch, cell: int) -> None:
    if cell in watch.lit and hides(room, cell):
        pop(ram, HIDDEN_POP, cell)
        signal(ram, CLOSE)
        return
    around = (neighbor(cell, direction) for direction in range(len(STEPS)))
    if any(spot is not None and spotted(room, watch, spot) for spot in around):
        set_word(ram, CLOSE_CALLS, min(COUNT_LIMIT, word(ram, CLOSE_CALLS) + 1))
        pop(ram, CLOSE_POP, cell)
        signal(ram, CLOSE)


def animate(ram: bytearray, move: int, path: tuple[int, ...], bumped: bool) -> None:
    ram[HERO_FROM] = ram[HERO_CELL]
    if move:
        ram[HERO_FACING] = heading(move)
    if bumped:
        signal(ram, BUMP)
        return
    if not path:
        return
    ram[HERO_CELL], ram[MOVE_TIMER] = path[-1], SLIDE_FRAMES
    ram[DASHED] = int(len(path) > 1)
    if len(path) > 1:
        ram[DASH_WAIT] = DASH_COOLDOWN
        burst(ram, cell_center(path[0]), SPARK, 6, 6)
    else:
        burst(ram, cell_center(ram[HERO_FROM]), DUST, 3, 4)
    signal(ram, DASH if len(path) > 1 else STEP)


def commit(ram: bytearray, move: int) -> None:
    room = current_room(ram)
    taken = word(ram, ROOM_LOOT)
    if dashing(move) and ram[DASH_WAIT]:
        move = move_code(heading(move), False)
    outcome = resolve(room, watch_now(ram, 0), watch_now(ram, 1), ram[HERO_CELL], move, locked_cells(room, taken))
    animate(ram, move, outcome.path, outcome.bumped)
    if outcome.caught:
        bust(ram, outcome.end)
        return
    for cell in outcome.path:
        pick(ram, room, cell)
    near_miss(ram, room, watch_now(ram, 0), outcome.end)
    if outcome.end == room.exit:
        leave_room(ram)
