from retrospeedlab.games.blinkwisp.areas import BOSS_AREA
from retrospeedlab.games.blinkwisp.blueprint import Room
from retrospeedlab.games.blinkwisp.body import hero_center
from retrospeedlab.games.blinkwisp.boss import update_boss
from retrospeedlab.games.blinkwisp.codes import CLEAR, JINGLE, NEXT_AREA, PIT, PLAY, SHIFT
from retrospeedlab.games.blinkwisp.effects import signal
from retrospeedlab.games.blinkwisp.grid import current_room, hero_tile
from retrospeedlab.games.blinkwisp.hands import use_hands
from retrospeedlab.games.blinkwisp.harm import fall
from retrospeedlab.games.blinkwisp.layout import (
    AREA,
    AREA_SPLITS,
    MODE,
    PREVIOUS_ROOM,
    ROOM,
    SHIFT_EDGE,
    SPLIT,
    SPLIT_SIZE,
)
from retrospeedlab.games.blinkwisp.modes import cue, switch
from retrospeedlab.games.blinkwisp.moths import update_moths
from retrospeedlab.games.blinkwisp.nell import update_nell
from retrospeedlab.games.blinkwisp.rooms import along_edge, edge_crossed, update_gate, walk_through
from retrospeedlab.games.blinkwisp.tuning import CLEAR_FRAMES, SHIFT_FRAMES
from retrospeedlab.games.blinkwisp.wisp import update_wisp


def record_split(ram: bytearray) -> None:
    split = AREA_SPLITS + ram[AREA] * SPLIT_SIZE
    ram[split : split + SPLIT_SIZE] = ram[SPLIT : SPLIT + SPLIT_SIZE]


def clear_area(ram: bytearray) -> None:
    record_split(ram)
    cue(ram, CLEAR, CLEAR_FRAMES)
    signal(ram, JINGLE)


def leave(ram: bytearray, room: Room, edge: int) -> None:
    target = room.exits[(edge, along_edge(ram, edge))]
    if target == NEXT_AREA:
        clear_area(ram)
        return
    ram[PREVIOUS_ROOM], ram[SHIFT_EDGE] = ram[ROOM], edge
    walk_through(ram, edge, target)
    switch(ram, SHIFT, SHIFT_FRAMES)


def update_play(ram: bytearray, held: int, pressed: int) -> None:
    room = current_room(ram)
    update_nell(ram, room, held)
    use_hands(ram, room, pressed)
    update_wisp(ram, room)
    update_moths(ram, room)
    if ram[AREA] == BOSS_AREA:
        update_boss(ram, room)
    update_gate(ram, room)
    if ram[MODE] != PLAY:
        return
    if hero_tile(ram, room, *hero_center(ram)) == PIT:
        fall(ram)
        return
    edge = edge_crossed(ram)
    if edge is not None:
        leave(ram, room, edge)
