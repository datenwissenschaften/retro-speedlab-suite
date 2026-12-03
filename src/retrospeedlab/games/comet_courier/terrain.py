from retrospeedlab.games.comet_courier.codes import CHIP, SMASH
from retrospeedlab.games.comet_courier.effects import add_score, chain, shake, signal, spark
from retrospeedlab.games.comet_courier.layout import GEMS_TAKEN, ROCKS_BROKEN
from retrospeedlab.games.comet_courier.stages import EMPTY, ROCK, SOLID, SPIKE, SPRING, Stage
from retrospeedlab.games.comet_courier.tuning import ROCK_SCORE, ROWS, TILE

BLOCKING = frozenset({SOLID, SPRING, ROCK})
SMASH_SHAKE = 6
TILE_SHIFT = 4


def flag_set(ram: bytes | bytearray, base: int, index: int) -> bool:
    return bool(ram[base + (index >> 3)] & (1 << (index & 7)))


def raise_flag(ram: bytearray, base: int, index: int) -> None:
    ram[base + (index >> 3)] |= 1 << (index & 7)


def kind_at(ram: bytes | bytearray, stage: Stage, column: int, row: int) -> int:
    if column < 0 or column >= stage.width or row < 0:
        return SOLID
    if row >= ROWS:
        return EMPTY
    index = row * stage.width + column
    kind = stage.kinds[index]
    if kind == ROCK and flag_set(ram, ROCKS_BROKEN, stage.rocks[index]):
        return EMPTY
    return kind


def kind_under(ram: bytes | bytearray, stage: Stage, x: int, y: int) -> int:
    return kind_at(ram, stage, x >> TILE_SHIFT, y >> TILE_SHIFT)


def blocks(ram: bytes | bytearray, stage: Stage, x: int, y: int) -> bool:
    return kind_under(ram, stage, x, y) in BLOCKING


def smash(ram: bytearray, stage: Stage, column: int, row: int) -> None:
    raise_flag(ram, ROCKS_BROKEN, stage.rocks[row * stage.width + column])
    add_score(ram, ROCK_SCORE)
    chain(ram, column * TILE, row * TILE)
    signal(ram, SMASH)
    shake(ram, SMASH_SHAKE)
    for corner_x, corner_y in ((0, 0), (8, 0), (0, 8), (8, 8)):
        spark(ram, column * TILE + corner_x, row * TILE + corner_y, CHIP)


def solid_column(ram: bytearray, stage: Stage, column: int, top: int, bottom: int, blazing: bool) -> bool:
    return any(
        solid_tile(ram, stage, column, row, blazing) for row in range(top >> TILE_SHIFT, (bottom >> TILE_SHIFT) + 1)
    )


def solid_row(ram: bytearray, stage: Stage, row: int, left: int, right: int, blazing: bool) -> bool:
    return any(
        solid_tile(ram, stage, column, row, blazing) for column in range(left >> TILE_SHIFT, (right >> TILE_SHIFT) + 1)
    )


def solid_tile(ram: bytearray, stage: Stage, column: int, row: int, blazing: bool) -> bool:
    kind = kind_at(ram, stage, column, row)
    if kind == ROCK and blazing:
        smash(ram, stage, column, row)
        return False
    return kind in BLOCKING


def spiked(ram: bytes | bytearray, stage: Stage, left: int, top: int, right: int, bottom: int) -> bool:
    corners = ((left, top), (right, top), (left, bottom), (right, bottom))
    return any(kind_under(ram, stage, x, y) == SPIKE for x, y in corners)


def gem_tiles(stage: Stage, left: int, top: int, right: int, bottom: int) -> set[int]:
    columns = range(left >> TILE_SHIFT, (right >> TILE_SHIFT) + 1)
    rows = range(max(0, top >> TILE_SHIFT), min(ROWS - 1, bottom >> TILE_SHIFT) + 1)
    return {
        stage.gems[row * stage.width + column]
        for row in rows
        for column in columns
        if row * stage.width + column in stage.gems
    }


def gem_taken(ram: bytes | bytearray, gem: int) -> bool:
    return flag_set(ram, GEMS_TAKEN, gem)
