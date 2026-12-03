from retrospeedlab.games.hushbeat.endless_levels import Level, endless_level
from retrospeedlab.games.hushbeat.grid import Room
from retrospeedlab.games.hushbeat.heists import HEISTS
from retrospeedlab.games.hushbeat.layout import CLEARED, ENDLESS, ENDLESS_SEED, HEIST, ROOM
from retrospeedlab.games.hushbeat.world_map import BOSS_ROOM, BOSS_SONG, FINAL_HEIST, ROOMS
from retrospeedlab.games.shared.ram import Memory, word


def in_endless(ram: Memory) -> bool:
    return bool(ram[ENDLESS])


def endless_now(ram: Memory) -> Level:
    return endless_level(word(ram, ENDLESS_SEED), word(ram, CLEARED))


def heist_rooms(ram: Memory) -> tuple[Room, ...]:
    if in_endless(ram):
        return endless_now(ram).rooms
    return ROOMS[ram[HEIST]]


def current_room(ram: Memory) -> Room:
    return heist_rooms(ram)[ram[ROOM]]


def stage_heist(ram: Memory) -> int:
    if in_endless(ram):
        return endless_now(ram).heists[ram[ROOM]]
    return ram[HEIST]


def opening_tempo(ram: Memory) -> int:
    if in_endless(ram):
        return endless_now(ram).tempo
    return HEISTS[ram[HEIST]].base_tempo


def in_final_heist(ram: Memory) -> bool:
    return not in_endless(ram) and ram[HEIST] == FINAL_HEIST


def in_boss_room(ram: Memory) -> bool:
    return in_final_heist(ram) and ram[ROOM] == BOSS_ROOM


def song_for(ram: Memory) -> int:
    return BOSS_SONG if in_boss_room(ram) else stage_heist(ram) + 1
