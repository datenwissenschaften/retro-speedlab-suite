from retrospeedlab.games.counterfall.areas import AREAS
from retrospeedlab.games.counterfall.endless_rooms import endless_level
from retrospeedlab.games.counterfall.grid import Room, compile_room
from retrospeedlab.games.counterfall.layout import AREA, ENDLESS, ENDLESS_CLEARED, ENDLESS_SEED, ROOM
from retrospeedlab.games.shared.ram import Memory, word

ROOMS = tuple(tuple(compile_room(plan) for plan in area.rooms) for area in AREAS)
FINAL_AREA = len(AREAS) - 1
BOSS_ROOM = len(ROOMS[FINAL_AREA]) - 1


def level_rooms(ram: Memory) -> tuple[Room, ...]:
    if ram[ENDLESS]:
        return endless_level(word(ram, ENDLESS_SEED), word(ram, ENDLESS_CLEARED)).rooms
    return ROOMS[ram[AREA]]


def current_room(ram: Memory) -> Room:
    return level_rooms(ram)[ram[ROOM]]


def in_boss_room(ram: Memory) -> bool:
    return not ram[ENDLESS] and ram[AREA] == FINAL_AREA and ram[ROOM] == BOSS_ROOM
