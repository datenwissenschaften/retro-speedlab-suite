from retrospeedlab.games.counterfall.ballast import update_ballast
from retrospeedlab.games.counterfall.boss import update_boss
from retrospeedlab.games.counterfall.codes import CLEAR, JINGLE, NEXT_AREA, PLAY
from retrospeedlab.games.counterfall.effects import signal
from retrospeedlab.games.counterfall.hazards import check_hazards
from retrospeedlab.games.counterfall.hero import update_hero
from retrospeedlab.games.counterfall.layout import BANNER, MODE, MODE_TIMER, ROOM_CLOCK
from retrospeedlab.games.counterfall.rooms import edge_crossed, ring_bells, walk_through
from retrospeedlab.games.counterfall.splits import record_split
from retrospeedlab.games.counterfall.tuning import CLEAR_FRAMES, COUNT_LIMIT
from retrospeedlab.games.counterfall.world_map import current_room, in_boss_room
from retrospeedlab.games.shared.ram import set_word, word


def clear_area(ram: bytearray) -> None:
    record_split(ram)
    ram[MODE], ram[MODE_TIMER] = CLEAR, CLEAR_FRAMES
    signal(ram, JINGLE)


def leave(ram: bytearray, edge: int) -> None:
    target = current_room(ram).exits[edge]
    if target == NEXT_AREA:
        clear_area(ram)
        return
    walk_through(ram, edge, target)


def update_play(ram: bytearray, held: int, pressed: int) -> None:
    room = current_room(ram)
    set_word(ram, ROOM_CLOCK, min(COUNT_LIMIT, word(ram, ROOM_CLOCK) + 1))
    ram[BANNER] = max(0, ram[BANNER] - 1)
    update_hero(ram, room, held, pressed)
    update_ballast(ram, room)
    if in_boss_room(ram):
        update_boss(ram, room)
    if ram[MODE] != PLAY:
        return
    check_hazards(ram, room)
    if ram[MODE] != PLAY:
        return
    ring_bells(ram, room)
    edge = edge_crossed(ram)
    if edge is not None:
        leave(ram, edge)
