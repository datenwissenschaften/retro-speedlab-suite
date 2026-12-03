from retrospeedlab.games.hushbeat.clock import reset_clock
from retrospeedlab.games.hushbeat.codes import (
    CLEAR,
    ESCAPE,
    FANFARE,
    FINALE,
    HUSH,
    JINGLE,
    PLAY,
    ROOM_BANNER,
    SHIFT,
    SMOKE,
    SOUTH,
)
from retrospeedlab.games.hushbeat.effects import banner, burst, cell_center, signal
from retrospeedlab.games.hushbeat.layout import (
    ACTED,
    DASH_WAIT,
    ENTRY_TEMPO,
    HEIST,
    HEIST_LOOT,
    HEIST_SPLITS,
    HERO_CELL,
    HERO_FACING,
    HERO_FROM,
    LOOT_TOTAL,
    MODE,
    MODE_TIMER,
    MOVE_TIMER,
    PENDING_TEMPO,
    QUEUED,
    ROOM,
    ROOM_BEAT,
    ROOM_LOOT,
    SONG,
    SONG_BAR,
    SPLIT,
    SPLIT_SIZE,
    TRIPPED,
    UNLOCK_TIMER,
    VERDICT_DUE,
)
from retrospeedlab.games.hushbeat.stage import current_room, heist_rooms, in_final_heist, song_for
from retrospeedlab.games.hushbeat.tuning import CLEAR_FRAMES, COUNT_LIMIT, FINALE_FRAMES
from retrospeedlab.games.shared.ram import set_word, word


def enter_room(ram: bytearray, index: int) -> None:
    ram[ROOM] = index
    start = current_room(ram).start
    ram[HERO_CELL], ram[HERO_FROM], ram[HERO_FACING] = start, start, SOUTH
    set_word(ram, ROOM_LOOT, 0)
    set_word(ram, ROOM_BEAT, 0)
    ram[ENTRY_TEMPO] = ram[PENDING_TEMPO]
    ram[QUEUED], ram[TRIPPED], ram[ACTED], ram[VERDICT_DUE] = 0, 0, 1, 0
    ram[DASH_WAIT], ram[MOVE_TIMER], ram[UNLOCK_TIMER] = 0, 0, 0
    ram[MODE] = SHIFT
    banner(ram, ROOM_BANNER)


def restart_room(ram: bytearray) -> None:
    ram[PENDING_TEMPO] = ram[ENTRY_TEMPO]
    enter_room(ram, ram[ROOM])
    ram[SONG] = song_for(ram)
    reset_clock(ram)


def begin_play(ram: bytearray) -> None:
    if ram[SONG] != song_for(ram):
        ram[SONG], ram[SONG_BAR] = song_for(ram), 0
    set_word(ram, ROOM_BEAT, 0)
    ram[MODE], ram[ACTED], ram[VERDICT_DUE] = PLAY, 1, 1


def record_split(ram: bytearray) -> None:
    split = HEIST_SPLITS + ram[HEIST] * SPLIT_SIZE
    ram[split : split + SPLIT_SIZE] = ram[SPLIT : SPLIT + SPLIT_SIZE]


def finish_heist(ram: bytearray) -> None:
    record_split(ram)
    signal(ram, HUSH)
    if in_final_heist(ram):
        ram[MODE], ram[MODE_TIMER] = FINALE, FINALE_FRAMES
        signal(ram, FANFARE)
        return
    ram[MODE], ram[MODE_TIMER] = CLEAR, CLEAR_FRAMES
    signal(ram, JINGLE)


def leave_room(ram: bytearray) -> None:
    taken = word(ram, ROOM_LOOT).bit_count()
    ram[HEIST_LOOT + ram[HEIST]] += taken
    set_word(ram, LOOT_TOTAL, min(COUNT_LIMIT, word(ram, LOOT_TOTAL) + taken))
    signal(ram, ESCAPE)
    if ram[ROOM] + 1 == len(heist_rooms(ram)):
        burst(ram, cell_center(current_room(ram).exit), SMOKE, 12, 6)
        finish_heist(ram)
        return
    enter_room(ram, ram[ROOM] + 1)
    burst(ram, cell_center(current_room(ram).start), SMOKE, 10, 6)
