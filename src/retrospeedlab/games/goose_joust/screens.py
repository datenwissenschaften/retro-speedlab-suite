import pyxel

from retrospeedlab.games.goose_joust.arenas import ARENAS, LAST_ARENA, Arena
from retrospeedlab.games.goose_joust.breeds import BREEDS
from retrospeedlab.games.goose_joust.codes import KEEP
from retrospeedlab.games.goose_joust.draw import haloed_sprite, scaled_sprite, sprite
from retrospeedlab.games.goose_joust.layout import (
    ARENA,
    ARENA_SPLITS,
    BEST_CHAIN,
    FRAME,
    HITS_TAKEN,
    LIVES,
    MODE_TIMER,
    RETRIES,
    SCORE,
    SPLIT,
    SPLIT_SIZE,
    TIMER,
    TOTAL_EGGS,
    TOTAL_UNSEATED,
    TUMBLES,
)
from retrospeedlab.games.goose_joust.looks import LOOKS
from retrospeedlab.games.goose_joust.palette import BEAK, GOLD, INK, MIST, NIGHT, RED, STONE, WHITE
from retrospeedlab.games.goose_joust.scenery import draw_back
from retrospeedlab.games.goose_joust.sheet import FONT
from retrospeedlab.games.goose_joust.stage import current_arena
from retrospeedlab.games.goose_joust.tuning import ARENA_TOP, SCREEN_WIDTH
from retrospeedlab.games.shared.clock import stopwatch
from retrospeedlab.games.shared.font import text_width, write, write_centered
from retrospeedlab.games.shared.ram import Memory, triple, word

BLINK_EVERY = 32
CAST_TOP = 116
PANEL_TOP, PANEL_HEIGHT = 40, 150
CAST_STEP = 20
MOST_SHOWN = 9
SPLIT_TOP, SPLIT_GAP = 96, 11


def card(arena: Arena, frame: int) -> None:
    accent = LOOKS[arena.piece].accent
    pyxel.cls(NIGHT)
    pyxel.camera(0, -ARENA_TOP)
    draw_back(arena, frame, frame)
    pyxel.camera()
    plaque(PANEL_TOP, PANEL_HEIGHT, accent)


def plaque(top: int, height: int, accent: int) -> None:
    pyxel.rect(0, top, SCREEN_WIDTH, height, INK)
    pyxel.line(0, top, SCREEN_WIDTH, top, accent)
    pyxel.line(0, top + height - 1, SCREEN_WIDTH, top + height - 1, accent)


def draw_cast(arena: Arena, frame: int) -> None:
    if arena.piece == KEEP:
        scaled_sprite("Queen up" if frame // 10 % 2 else "Queen down", 112, CAST_TOP - 6, 1, False)
        return
    count = min(arena.roster, MOST_SHOWN)
    left = (SCREEN_WIDTH - count * CAST_STEP + 4) // 2
    for index in range(count):
        name = BREEDS[arena.breeds[index % len(arena.breeds)]].name.capitalize()
        look = f"{name} up" if (frame // 8 + index) % 2 else f"{name} down"
        haloed_sprite(look, left + index * CAST_STEP, CAST_TOP, True, LOOKS[arena.piece].halo)


def draw_lives(ram: Memory, y: int) -> None:
    count = ram[LIVES]
    left = (SCREEN_WIDTH - count * 10) // 2
    for index in range(count):
        sprite("Life", left + index * 10, y, False)


def draw_intro(ram: Memory) -> None:
    arena = current_arena(ram)
    accent = LOOKS[arena.piece].accent
    card(arena, ram[FRAME])
    tag = "THE FINALE" if ram[ARENA] == LAST_ARENA else f"ARENA {ram[ARENA] + 1} OF {len(ARENAS)}"
    write_centered(FONT, 52, tag, (accent, NIGHT), 1)
    write_centered(FONT, 68, arena.name, (WHITE, NIGHT), 2)
    write_centered(FONT, 94, arena.hint, (MIST, INK), 1)
    draw_cast(arena, ram[FRAME])
    draw_lives(ram, 142)
    if ram[RETRIES]:
        write_centered(FONT, 156, f"TRY {ram[RETRIES] + 1}", (RED, INK), 1)
    write_centered(FONT, 172, f"TIME {stopwatch(triple(ram, TIMER))}", (STONE, INK), 1)


def draw_clear(ram: Memory) -> None:
    top = 74
    plaque(top - 10, 60, LOOKS[current_arena(ram).piece].accent)
    write_centered(FONT, top, "ARENA CLEAR!", (GOLD, INK), 2)
    write_centered(FONT, top + 22, f"SPLIT {stopwatch(triple(ram, SPLIT))}", (WHITE, INK), 1)
    if not ram[HITS_TAKEN]:
        write_centered(FONT, top + 34, "NOT A FEATHER LOST. +1 GOOSE", (BEAK, INK), 1)


def draw_crown(ram: Memory) -> None:
    top = 60
    plaque(top - 10, 44, GOLD)
    write_centered(FONT, top, "QUEEN UNSEATED!", (GOLD, INK), 2)
    write_centered(FONT, top + 20, stopwatch(triple(ram, TIMER)), (WHITE, INK), 1)


def split_line(ram: Memory, index: int) -> None:
    y = SPLIT_TOP + index * SPLIT_GAP
    write(FONT, 44, y, f"{index + 1} {ARENAS[index].name}", MIST, 1)
    text = stopwatch(triple(ram, ARENA_SPLITS + index * SPLIT_SIZE))
    write(FONT, 212 - text_width(text, 1), y, text, WHITE, 1)


def crowned_goose(frame: int) -> None:
    scaled_sprite("Goose stand" if frame // 20 % 2 else "Goose walk", 112, 172, 2, False)
    pyxel.rect(118, 167, 9, 3, GOLD)
    for x in (118, 122, 126):
        pyxel.pset(x, 166, GOLD)


def draw_win(ram: Memory) -> None:
    pyxel.cls(NIGHT)
    frame = ram[FRAME]
    write_centered(FONT, 12, "THE MILLPOND IS YOURS", (GOLD, INK), 2)
    write_centered(FONT, 34, stopwatch(triple(ram, TIMER)), (WHITE, INK), 2)
    write_centered(FONT, 56, f"SCORE {triple(ram, SCORE)}", (BEAK, INK), 1)
    stats = f"UNSEATED {word(ram, TOTAL_UNSEATED)}  EGGS {word(ram, TOTAL_EGGS)}  COMBO X{ram[BEST_CHAIN]}"
    write_centered(FONT, 68, stats, (MIST, INK), 1)
    write_centered(FONT, 80, f"TUMBLES {ram[TUMBLES]}", (RED if ram[TUMBLES] else MIST, INK), 1)
    for index in range(len(ARENAS)):
        split_line(ram, index)
    crowned_goose(frame)
    if not ram[MODE_TIMER] and frame // BLINK_EVERY % 2 == 0:
        write_centered(FONT, 222, "PRESS ENTER", (WHITE, INK), 1)
