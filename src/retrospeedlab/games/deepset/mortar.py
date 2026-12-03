from retrospeedlab.games.deepset.body import Box, hero_pixel
from retrospeedlab.games.deepset.boss import strike_boss
from retrospeedlab.games.deepset.codes import CHIP, DUST, GLINT, HAZARDS, LEDGE, PAVE, POP_SET, SHOOT, SOLIDS, SPLAT
from retrospeedlab.games.deepset.effects import popup, signal, spray
from retrospeedlab.games.deepset.foes import strike_foes
from retrospeedlab.games.deepset.grid import Depth
from retrospeedlab.games.deepset.layout import (
    AMMO,
    FIRE_COOLDOWN,
    GLOB_LIFE,
    GLOB_SIZE,
    GLOB_SLOTS,
    GLOB_X,
    GLOB_Y,
    GLOBS,
    HERO_VY,
    MUZZLE,
    PAVES,
    SHOTS,
)
from retrospeedlab.games.deepset.terrain import cell_span, pave, tile_at
from retrospeedlab.games.deepset.tuning import (
    COUNT_LIMIT,
    FIRE_DELAY,
    GLOB_FRAMES,
    GLOB_HEIGHT,
    GLOB_SPEED,
    GLOB_WIDTH,
    HERO_HEIGHT,
    HERO_WIDTH,
    PAVE_REACH,
    RECOIL,
    TILE,
)
from retrospeedlab.games.shared.ram import set_word, signed_word, word

IMPACTS = SOLIDS | HAZARDS | {LEDGE}
GLOBS_END = GLOBS + GLOB_SLOTS * GLOB_SIZE
MUZZLE_FRAMES = 4


def glob_sweep(x: int, y: int) -> Box:
    return x - GLOB_WIDTH // 2, y, GLOB_WIDTH, GLOB_HEIGHT + GLOB_SPEED


def fire(ram: bytearray) -> None:
    free = [base for base in range(GLOBS, GLOBS_END, GLOB_SIZE) if not ram[base + GLOB_LIFE]]
    if not free:
        return
    base = free[0]
    x, y = hero_pixel(ram)
    ram[base + GLOB_LIFE], ram[base + GLOB_X] = GLOB_FRAMES, x + HERO_WIDTH // 2
    set_word(ram, base + GLOB_Y, y + HERO_HEIGHT)
    ram[AMMO] -= 1
    ram[FIRE_COOLDOWN], ram[MUZZLE] = FIRE_DELAY, MUZZLE_FRAMES
    set_word(ram, SHOTS, min(COUNT_LIMIT, word(ram, SHOTS) + 1))
    set_word(ram, HERO_VY, min(signed_word(ram, HERO_VY), RECOIL))
    signal(ram, SHOOT)
    spray(ram, (x + HERO_WIDTH // 2, y + HERO_HEIGHT), DUST, 2, (0, 4))


def impact_row(ram: bytearray, depth: Depth, sweep: Box) -> int | None:
    columns = cell_span(sweep[0], sweep[2])
    for row in cell_span(sweep[1], sweep[3]):
        if any(tile_at(ram, depth, column, row) in IMPACTS for column in columns):
            return row
    return None


def set_mortar(ram: bytearray, depth: Depth, x: int, row: int) -> None:
    own = cell_span(x - GLOB_WIDTH // 2, GLOB_WIDTH)
    center = x // TILE
    on_hazard = any(depth.code(column, row) in HAZARDS for column in own)
    reach = range(center - PAVE_REACH, center + PAVE_REACH + 1)
    paved = on_hazard and any([pave(ram, depth, column, row) for column in reach])
    spot = (x, row * TILE)
    if not paved:
        signal(ram, SPLAT)
        spray(ram, spot, CHIP, 4, (0, -6))
        return
    set_word(ram, PAVES, min(COUNT_LIMIT, word(ram, PAVES) + 1))
    signal(ram, PAVE)
    popup(ram, (x, row * TILE - TILE), POP_SET, 0)
    spray(ram, spot, GLINT, 8, (0, -5))


def move_glob(ram: bytearray, depth: Depth, base: int) -> None:
    ram[base + GLOB_LIFE] -= 1
    x, y = ram[base + GLOB_X], word(ram, base + GLOB_Y)
    sweep = glob_sweep(x, y)
    if strike_foes(ram, depth, sweep) or strike_boss(ram, sweep):
        ram[base + GLOB_LIFE] = 0
        return
    row = impact_row(ram, depth, sweep)
    if row is not None:
        ram[base + GLOB_LIFE] = 0
        set_mortar(ram, depth, x, row)
        return
    set_word(ram, base + GLOB_Y, y + GLOB_SPEED)
    if not ram[base + GLOB_LIFE]:
        spray(ram, (x, y + GLOB_HEIGHT), DUST, 3, (0, 2))


def update_globs(ram: bytearray, depth: Depth) -> None:
    for base in range(GLOBS, GLOBS_END, GLOB_SIZE):
        if ram[base + GLOB_LIFE]:
            move_glob(ram, depth, base)


def clear_globs(ram: bytearray) -> None:
    ram[GLOBS:GLOBS_END] = bytes(GLOBS_END - GLOBS)
