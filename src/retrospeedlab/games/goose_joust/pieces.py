from retrospeedlab.games.goose_joust.arenas import Arena
from retrospeedlab.games.goose_joust.bell import ring_bell
from retrospeedlab.games.goose_joust.body import Ledge
from retrospeedlab.games.goose_joust.codes import CHIMNEY, GUST, POND, TIDE, WATER, WIND
from retrospeedlab.games.goose_joust.forge import stoke_forge
from retrospeedlab.games.goose_joust.layout import BODY_GROUND, BODY_VY, BODY_X, BODY_Y, CLOCK
from retrospeedlab.games.goose_joust.riders import bodies
from retrospeedlab.games.goose_joust.trig import swing
from retrospeedlab.games.goose_joust.tuning import SUB, WIDE
from retrospeedlab.games.shared.ram import Memory, set_byte, set_word, signed_byte, word

WATER_LINE = 198
TIDE_LINE, TIDE_REACH, TIDE_PERIOD = 176, 26, 1200
PAD_WIDTH = 24
PADS = ((70, 46, 840, 0), (150, 36, 660, 300))
GALE_PERIOD, CALM_FRAMES, GALE_WARNING = 720, 300, 60
GALE_EVERY = 2
DRAFTS = ((32, 24, 118), (176, 24, 98))
DRAFT_PULL, DRAFT_RISE = 2, 20


def clock(ram: Memory) -> int:
    return word(ram, CLOCK)


def pad_left(pad: tuple[int, int, int, int], time: int) -> int:
    center, reach, period, phase = pad
    return center + swing(time + phase, period, reach)


def pads(time: int) -> tuple[Ledge, ...]:
    return tuple(
        Ledge(pad_left(pad, time), WATER_LINE - 2, PAD_WIDTH, pad_left(pad, time) - pad_left(pad, time - 1))
        for pad in PADS
    )


def arena_ledges(arena: Arena, time: int) -> tuple[Ledge, ...]:
    return arena.ledges + pads(time) if arena.piece == POND else arena.ledges


def water_line(arena: Arena, time: int) -> int | None:
    if arena.piece == TIDE:
        return TIDE_LINE - swing(time, TIDE_PERIOD, TIDE_REACH)
    return WATER_LINE if arena.floor == WATER else None


def gale(arena: Arena, time: int) -> int:
    if arena.piece != WIND or time % GALE_PERIOD < CALM_FRAMES:
        return 0
    return 1 if time // GALE_PERIOD % 2 == 0 else -1


def gale_coming(arena: Arena, time: int) -> bool:
    return arena.piece == WIND and CALM_FRAMES - GALE_WARNING <= time % GALE_PERIOD < CALM_FRAMES


def blow(ram: bytearray, direction: int) -> int:
    if clock(ram) % GALE_EVERY:
        return 0
    for base in bodies(ram):
        if not ram[base + BODY_GROUND]:
            set_word(ram, base + BODY_X, (word(ram, base + BODY_X) + direction * SUB) % WIDE)
    return GUST if clock(ram) % GALE_PERIOD == CALM_FRAMES else 0


def in_draft(x: int, y: int) -> bool:
    return any(left <= x < left + width and y < bottom for left, width, bottom in DRAFTS)


def lift(ram: bytearray) -> None:
    for base in bodies(ram):
        x, y = word(ram, base + BODY_X) // SUB, word(ram, base + BODY_Y) // SUB
        if not ram[base + BODY_GROUND] and in_draft(x, y):
            set_byte(ram, base + BODY_VY, max(-DRAFT_RISE, signed_byte(ram, base + BODY_VY) - DRAFT_PULL))


def update_piece(ram: bytearray, arena: Arena) -> int:
    set_word(ram, CLOCK, (clock(ram) + 1) & 0xFFFF)
    direction = gale(arena, clock(ram))
    if direction:
        return blow(ram, direction)
    if arena.piece == CHIMNEY:
        lift(ram)
        return stoke_forge(ram)
    return ring_bell(ram, arena)
