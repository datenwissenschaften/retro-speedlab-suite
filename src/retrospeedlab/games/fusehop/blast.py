from retrospeedlab.games.fusehop.borer import borer_active, borer_tiles, hit_borer
from retrospeedlab.games.fusehop.codes import (
    BREAK,
    CHAIN_BANNER,
    CRATE,
    DUST,
    EMPTY_JAR,
    FLOOR,
    FOE_DOWN,
    FREED,
    FREED_BANNER,
    LEFT,
    LIFT,
    LOCKED_LIFT,
    MORE_JARS,
    PIN,
    POP,
    QUICK_FUSE,
    RIGHT,
    SHARD,
    SPARK,
    STEPS,
    UP,
)
from retrospeedlab.games.fusehop.codes import DOWN as FACE_DOWN
from retrospeedlab.games.fusehop.effects import banner, burst, shake, signal
from retrospeedlab.games.fusehop.foes import foes_on, remove_foe
from retrospeedlab.games.fusehop.grid import border, find, kind, pins_left, screen_point, set_kind, tile_center
from retrospeedlab.games.fusehop.hero import hero_tile, launch
from retrospeedlab.games.fusehop.jars import jar_at
from retrospeedlab.games.fusehop.layout import (
    AIRBORNE,
    BLAST_SIZE,
    BLAST_TILE,
    BLAST_TIMER,
    BLASTS,
    CHAIN,
    CHAIN_TIMER,
    CRATES_BLOWN,
    DROP_RNG,
    FACING,
    FOES_BLOWN,
    JAR_FUSE,
    JAR_STATE,
    JAR_TILE,
    PINS_BLOWN,
)
from retrospeedlab.games.fusehop.tuning import (
    BLAST_FRAMES,
    BLAST_REACH,
    BLAST_SLOTS,
    BYTE_LIMIT,
    CHAIN_FRAMES,
    COLUMNS,
    COUNT_LIMIT,
    DROP_CHANCE,
    ROWS,
    SHAKE_FRAMES,
)
from retrospeedlab.games.shared.lcg import next_random
from retrospeedlab.games.shared.ram import set_word, word

CHAIN_DELAY = 5
BLAST_SLOT_ADDRESSES = tuple(BLASTS + slot * BLAST_SIZE for slot in range(BLAST_SLOTS))


def blast_area(tile: int) -> set[int]:
    row, column = divmod(tile, COLUMNS)
    reach = range(-BLAST_REACH, BLAST_REACH + 1)
    return {
        (row + dy) * COLUMNS + column + dx
        for dy in reach
        for dx in reach
        if 0 <= row + dy < ROWS and 0 <= column + dx < COLUMNS
    }


def tick_blasts(ram: bytearray) -> None:
    for slot in BLAST_SLOT_ADDRESSES:
        ram[slot + BLAST_TIMER] = max(0, ram[slot + BLAST_TIMER] - 1)


def show_blast(ram: bytearray, tile: int) -> None:
    slot = min(BLAST_SLOT_ADDRESSES, key=lambda address: ram[address + BLAST_TIMER])
    ram[slot + BLAST_TILE], ram[slot + BLAST_TIMER] = tile, BLAST_FRAMES


def count(ram: bytearray, address: int) -> None:
    set_word(ram, address, min(COUNT_LIMIT, word(ram, address) + 1))


def break_crate(ram: bytearray, tile: int) -> None:
    roll = next_random(ram, DROP_RNG)
    set_kind(ram, tile, (MORE_JARS if roll % 2 else QUICK_FUSE) if roll < DROP_CHANCE else FLOOR)
    count(ram, CRATES_BLOWN)
    burst(ram, screen_point(tile_center(tile)), SHARD, 6, 3)
    signal(ram, BREAK)


def break_pin(ram: bytearray, tile: int) -> None:
    set_kind(ram, tile, FLOOR)
    count(ram, PINS_BLOWN)
    burst(ram, screen_point(tile_center(tile)), SPARK, 8, 3)
    if pins_left(ram):
        return
    lift = find(ram, LOCKED_LIFT)
    if lift < 0:
        return
    set_kind(ram, lift, LIFT)
    banner(ram, FREED_BANNER, 0)
    burst(ram, screen_point(tile_center(lift)), SPARK, 14, 3)
    signal(ram, FREED)


def launch_way(source: int, target: int, facing: int) -> int:
    source_row, source_column = divmod(source, COLUMNS)
    row, column = divmod(target, COLUMNS)
    if column != source_column:
        return RIGHT if column > source_column else LEFT
    if row != source_row:
        return FACE_DOWN if row > source_row else UP
    return facing % len(STEPS)


def chain(ram: bytearray) -> None:
    ram[CHAIN] = min(BYTE_LIMIT, ram[CHAIN] + 1) if ram[CHAIN_TIMER] else 1
    ram[CHAIN_TIMER] = CHAIN_FRAMES
    if ram[CHAIN] > 1:
        banner(ram, CHAIN_BANNER, ram[CHAIN])


def explode(ram: bytearray, slot: int) -> None:
    tile = ram[slot + JAR_TILE]
    ram[slot + JAR_STATE] = EMPTY_JAR
    area = blast_area(tile)
    show_blast(ram, tile)
    chain(ram)
    for spot in sorted(area):
        if kind(ram, spot) == CRATE and not border(spot):
            break_crate(ram, spot)
        elif kind(ram, spot) == PIN:
            break_pin(ram, spot)
        other = jar_at(ram, spot)
        if other is not None:
            ram[other + JAR_FUSE] = min(ram[other + JAR_FUSE], CHAIN_DELAY)
    for foe in foes_on(ram, area):
        remove_foe(ram, foe)
        count(ram, FOES_BLOWN)
        signal(ram, FOE_DOWN)
    if borer_active(ram) and borer_tiles(ram) & area:
        hit_borer(ram)
    if not ram[AIRBORNE] and hero_tile(ram) in area:
        launch(ram, launch_way(tile, hero_tile(ram), ram[FACING]))
    burst(ram, screen_point(tile_center(tile)), SPARK, 10, 3)
    burst(ram, screen_point(tile_center(tile)), DUST, 6, 2)
    shake(ram, SHAKE_FRAMES)
    signal(ram, POP)
