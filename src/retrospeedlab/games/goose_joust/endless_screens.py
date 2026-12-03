import pyxel

from retrospeedlab.games.goose_joust.draw import scaled_sprite, sprite
from retrospeedlab.games.goose_joust.layout import FRAME, MODE_TIMER, SCORE, TIMER, TOTAL_UNSEATED
from retrospeedlab.games.goose_joust.looks import LOOKS
from retrospeedlab.games.goose_joust.palette import GOLD, INK, MIST, NIGHT, RED, STONE, WHITE
from retrospeedlab.games.goose_joust.screens import BLINK_EVERY, card, draw_cast, draw_lives
from retrospeedlab.games.goose_joust.sheet import FONT
from retrospeedlab.games.goose_joust.stage import cleared, current_arena
from retrospeedlab.games.shared.clock import stopwatch
from retrospeedlab.games.shared.font import write_centered
from retrospeedlab.games.shared.ram import Memory, triple, word

EGG_PILE = ((-14, 0), (-4, -5), (6, 2), (14, -3), (0, 7))


def draw_endless_intro(ram: Memory) -> None:
    arena = current_arena(ram)
    accent = LOOKS[arena.piece].accent
    card(arena, ram[FRAME])
    write_centered(FONT, 52, f"ENDLESS  ARENA {cleared(ram) + 1}", (accent, NIGHT), 1)
    write_centered(FONT, 68, arena.name, (WHITE, NIGHT), 2)
    write_centered(FONT, 94, arena.hint, (MIST, INK), 1)
    draw_cast(arena, ram[FRAME])
    draw_lives(ram, 142)
    write_centered(FONT, 172, f"TIME {stopwatch(triple(ram, TIMER))}", (STONE, INK), 1)


def draw_endless_over(ram: Memory) -> None:
    pyxel.cls(NIGHT)
    write_centered(FONT, 40, "PLUCKED", (RED, INK), 2)
    write_centered(FONT, 70, "ARENAS CLEARED", (MIST, INK), 1)
    write_centered(FONT, 82, f"{cleared(ram)}", (GOLD, INK), 2)
    write_centered(FONT, 108, f"SCORE {triple(ram, SCORE)}   UNSEATED {word(ram, TOTAL_UNSEATED)}", (WHITE, INK), 1)
    write_centered(FONT, 120, f"TIME {stopwatch(triple(ram, TIMER))}", (WHITE, INK), 1)
    scaled_sprite("Goose tumble", 112, 136, 2, ram[FRAME] // 16 % 2 == 0)
    for index, (dx, dy) in enumerate(EGG_PILE):
        sprite("Egg", 124 + dx + dx, 176 + dy + index % 2, False)
    if not ram[MODE_TIMER] and ram[FRAME] // BLINK_EVERY % 2 == 0:
        write_centered(FONT, 190, "PRESS ENTER", (WHITE, INK), 1)
