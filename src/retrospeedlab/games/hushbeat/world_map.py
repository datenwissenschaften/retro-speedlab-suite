from retrospeedlab.games.hushbeat.grid import compile_room
from retrospeedlab.games.hushbeat.heists import HEISTS

ROOMS = tuple(tuple(compile_room(plan) for plan in heist.rooms) for heist in HEISTS)
FINAL_HEIST = len(HEISTS) - 1
BOSS_ROOM = len(ROOMS[FINAL_HEIST]) - 1
TITLE_SONG = 0
BOSS_SONG = len(HEISTS) + 1
