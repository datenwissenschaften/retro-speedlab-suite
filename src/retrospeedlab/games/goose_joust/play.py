from retrospeedlab.games.goose_joust.arenas import LAST_ARENA, Arena
from retrospeedlab.games.goose_joust.body import spot
from retrospeedlab.games.goose_joust.codes import BONUS, CHIMNEY, CLEAR, CROWN, HURT, KEEP, MUSIC
from retrospeedlab.games.goose_joust.effects import signal
from retrospeedlab.games.goose_joust.eggs import gather, laid, update_eggs
from retrospeedlab.games.goose_joust.forge import scorched
from retrospeedlab.games.goose_joust.harm import rescue, soaked, tumble
from retrospeedlab.games.goose_joust.hero import update_hero
from retrospeedlab.games.goose_joust.joust import joust
from retrospeedlab.games.goose_joust.layout import (
    ARENA,
    ARENA_SPLITS,
    FRAME,
    HERO,
    HITS_TAKEN,
    INVULNERABLE,
    LIVES,
    MODE,
    MODE_TIMER,
    SPAWNED,
    SPLIT,
    SPLIT_SIZE,
)
from retrospeedlab.games.goose_joust.pieces import arena_ledges, clock, update_piece, water_line
from retrospeedlab.games.goose_joust.queen import queen_alive, queen_joust, update_queen
from retrospeedlab.games.goose_joust.riders import present
from retrospeedlab.games.goose_joust.rivals import spawn_rivals, update_rivals
from retrospeedlab.games.goose_joust.score import add_score
from retrospeedlab.games.goose_joust.stage import current_arena, in_endless
from retrospeedlab.games.goose_joust.tuning import CLEAN_POINTS, CLEAR_FRAMES, CROWN_FRAMES, MOST_LIVES
from retrospeedlab.games.shared.ram import set_triple, triple


def arena_done(ram: bytearray, arena: Arena) -> bool:
    if arena.piece == KEEP:
        return not queen_alive(ram)
    return ram[SPAWNED] >= arena.roster and not present(ram) and not laid(ram)


def finish_arena(ram: bytearray) -> None:
    if not in_endless(ram):
        set_triple(ram, ARENA_SPLITS + min(ram[ARENA], LAST_ARENA) * SPLIT_SIZE, triple(ram, SPLIT))
    if not ram[HITS_TAKEN]:
        ram[LIVES] = min(MOST_LIVES, ram[LIVES] + 1)
        add_score(ram, CLEAN_POINTS)
        signal(ram, BONUS)
    final = not in_endless(ram) and ram[ARENA] == LAST_ARENA
    ram[MODE], ram[MODE_TIMER] = (CROWN, CROWN_FRAMES) if final else (CLEAR, CLEAR_FRAMES)
    signal(ram, MUSIC)


def hazards(ram: bytearray, arena: Arena, water: int | None) -> int:
    if arena.piece == CHIMNEY and not ram[INVULNERABLE] and scorched(ram, *spot(ram, HERO)):
        return HURT
    if soaked(ram, water) and water is not None:
        return rescue(ram, water) if ram[INVULNERABLE] else HURT
    return 0


def update_play(ram: bytearray, held: int, pressed: int) -> None:
    arena = current_arena(ram)
    frame = ram[FRAME]
    events = update_piece(ram, arena)
    ledges, water = arena_ledges(arena, clock(ram)), water_line(arena, clock(ram))
    events |= update_hero(ram, held, pressed, ledges, frame)
    events |= spawn_rivals(ram, arena)
    events |= update_rivals(ram, ledges, water, frame)
    events |= update_eggs(ram, ledges, water, frame)
    if arena.piece == KEEP and queen_alive(ram):
        update_queen(ram)
        events |= queen_joust(ram, arena)
    events |= joust(ram) | gather(ram) | hazards(ram, arena, water)
    signal(ram, events & ~HURT)
    if events & HURT:
        signal(ram, tumble(ram, water))
    elif arena_done(ram, arena):
        finish_arena(ram)
