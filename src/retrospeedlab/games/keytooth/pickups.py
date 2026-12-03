from retrospeedlab.games.keytooth.codes import ALTAR, GLINT, PICKUP, RELIC, RELIC_BANNER, TOOTH
from retrospeedlab.games.keytooth.effects import GAIN, banner, burst, popup, signal
from retrospeedlab.games.keytooth.layout import (
    ALTAR_USED,
    GRIND,
    LOOSE,
    LOOSE_LIFE,
    LOOSE_SIZE,
    LOOSE_SLOTS,
    LOOSE_X,
    LOOSE_Y,
    RELICS,
    ROOM,
    TAKEN,
    TEETH,
)
from retrospeedlab.games.keytooth.plans import FloorPlan, RoomPlan
from retrospeedlab.games.keytooth.tine import owns
from retrospeedlab.games.keytooth.tuning import ALTAR_BONUS, GRIND_FRAMES, LOOSE_REACH, MAX_TEETH, PICK_REACH, TILE
from retrospeedlab.games.shared.ram import Memory, set_word, word

LOOSE_END = LOOSE + LOOSE_SLOTS * LOOSE_SIZE
HALF_TILE = TILE // 2
POPUP_RISE = 14
GLINT_SPREAD = 5
TEETH_GIFT = 4


def loose_bases() -> range:
    return range(LOOSE, LOOSE_END, LOOSE_SIZE)


def drop_tooth(ram: bytearray, x: int, y: int) -> None:
    base = next((base for base in loose_bases() if not ram[base + LOOSE_LIFE]), None)
    if base is None:
        return
    ram[base + LOOSE_LIFE], ram[base + LOOSE_X], ram[base + LOOSE_Y] = 1, x, y


def clear_loose(ram: bytearray) -> None:
    ram[LOOSE:LOOSE_END] = bytes(LOOSE_END - LOOSE)


def near(hero: tuple[int, int], x: int, y: int, reach: int) -> bool:
    return abs(hero[0] - x) < reach and abs(hero[1] - y) < reach


def gain_tooth(ram: bytearray, x: int, y: int) -> bool:
    if ram[TEETH] >= MAX_TEETH:
        return False
    ram[TEETH] += 1
    popup(ram, x, y - POPUP_RISE, GAIN)
    burst(ram, x, y, GLINT, GLINT_SPREAD)
    signal(ram, PICKUP)
    return True


def spot_center(column: int, row: int) -> tuple[int, int]:
    return column * TILE + HALF_TILE, row * TILE + HALF_TILE


def orb_centers(column: int, row: int) -> tuple[tuple[int, int], tuple[int, int]]:
    return spot_center(column - 1, row), spot_center(column + 1, row)


def room_tooth_taken(ram: Memory, index: int) -> bool:
    return bool(word(ram, TAKEN) >> index & 1)


def collect_room_tooth(ram: bytearray, here: RoomPlan, hero: tuple[int, int]) -> None:
    spot = here.item(TOOTH)
    if spot is None or room_tooth_taken(ram, ram[ROOM]):
        return
    x, y = spot_center(spot.column, spot.row)
    if near(hero, x, y, LOOSE_REACH) and gain_tooth(ram, x, y):
        set_word(ram, TAKEN, word(ram, TAKEN) | 1 << ram[ROOM])


def take_relic(ram: bytearray, relic: int, x: int, y: int) -> None:
    ram[ALTAR_USED] = 1
    burst(ram, x, y, GLINT, GLINT_SPREAD * 2)
    signal(ram, RELIC)
    if owns(ram, relic):
        ram[TEETH] = min(MAX_TEETH, ram[TEETH] + ALTAR_BONUS)
        banner(ram, RELIC_BANNER, TEETH_GIFT)
        return
    ram[RELICS] |= 1 << relic
    banner(ram, RELIC_BANNER, relic)


def visit_altar(ram: bytearray, plan: FloorPlan, here: RoomPlan, hero: tuple[int, int]) -> None:
    spot = here.item(ALTAR)
    if spot is None or ram[ALTAR_USED]:
        return
    for relic, (x, y) in zip(plan.relics, orb_centers(spot.column, spot.row), strict=True):
        if near(hero, x, y, PICK_REACH):
            take_relic(ram, relic, x, y)
            return


def grind(ram: bytearray, hero: tuple[int, int]) -> None:
    if ram[TEETH]:
        set_word(ram, GRIND, 0)
        return
    ground = word(ram, GRIND) + 1
    set_word(ram, GRIND, 0 if ground >= GRIND_FRAMES else ground)
    if ground >= GRIND_FRAMES:
        gain_tooth(ram, *hero)


def collect(ram: bytearray, plan: FloorPlan, here: RoomPlan, hero: tuple[int, int]) -> None:
    grind(ram, hero)
    for base in loose_bases():
        x, y = ram[base + LOOSE_X], ram[base + LOOSE_Y]
        if ram[base + LOOSE_LIFE] and near(hero, x, y, LOOSE_REACH) and gain_tooth(ram, x, y):
            ram[base + LOOSE_LIFE] = 0
    collect_room_tooth(ram, here, hero)
    visit_altar(ram, plan, here, hero)
