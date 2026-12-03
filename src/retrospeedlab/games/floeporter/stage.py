from retrospeedlab.games.floeporter.endless_rooms import endless_room
from retrospeedlab.games.floeporter.floes import FINALE_NAME, FLOES
from retrospeedlab.games.floeporter.layout import CLEARED, ENDLESS, FLOE, ROOM, RUN_SEED
from retrospeedlab.games.floeporter.room import Room
from retrospeedlab.games.floeporter.tuning import ROOMS_PER_FLOE
from retrospeedlab.games.shared.ram import Memory, word

FINALE_FLOE = len(FLOES) - 1


def in_endless(ram: Memory) -> bool:
    return bool(ram[ENDLESS])


def cleared(ram: Memory) -> int:
    return word(ram, CLEARED)


def floe_index(ram: Memory) -> int:
    return min(ram[FLOE], FINALE_FLOE)


def room_index(ram: Memory) -> int:
    if in_endless(ram):
        return cleared(ram) % ROOMS_PER_FLOE
    return min(ram[ROOM], len(FLOES[floe_index(ram)].rooms) - 1)


def at_finale(ram: Memory) -> bool:
    return not in_endless(ram) and floe_index(ram) == FINALE_FLOE


def current_room(ram: Memory) -> Room:
    if in_endless(ram):
        return endless_room(word(ram, RUN_SEED), cleared(ram))
    return FLOES[floe_index(ram)].rooms[room_index(ram)]


def first_room(ram: Memory) -> bool:
    return room_index(ram) == 0


def last_room(ram: Memory) -> bool:
    if in_endless(ram):
        return room_index(ram) == ROOMS_PER_FLOE - 1
    return room_index(ram) == len(FLOES[floe_index(ram)].rooms) - 1


def floe_name(ram: Memory) -> str:
    if in_endless(ram):
        return f"ENDLESS FLOE {cleared(ram) // ROOMS_PER_FLOE + 1}"
    return FINALE_NAME if at_finale(ram) else FLOES[floe_index(ram)].name


def room_label(ram: Memory) -> str:
    if in_endless(ram):
        return f"ENDLESS {cleared(ram) + 1}"
    return f"{floe_name(ram)} {room_index(ram) + 1}"
