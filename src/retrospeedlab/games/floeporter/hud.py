import pyxel

from retrospeedlab.games.floeporter import layout as at
from retrospeedlab.games.floeporter.board import stuck
from retrospeedlab.games.floeporter.codes import PLAY
from retrospeedlab.games.floeporter.draw import label
from retrospeedlab.games.floeporter.palette import GREEN, INK, NIGHT, RED, ROPE, WAVE, WHITE
from retrospeedlab.games.floeporter.sheet import FONT
from retrospeedlab.games.floeporter.stage import floe_index, in_endless, room_index, room_label
from retrospeedlab.games.floeporter.tuning import RESTART_FRAMES, SCREEN_HEIGHT, SCREEN_WIDTH
from retrospeedlab.games.shared.card import draw_card
from retrospeedlab.games.shared.clock import stopwatch
from retrospeedlab.games.shared.ram import Memory, triple, word

HUD_HEIGHT = 14
TEXT_Y = 4
MOVES_X, PAR_X, CLOCK_X = 108, 162, 204
HINT_Y = SCREEN_HEIGHT - 11
THAW_Y = HUD_HEIGHT + 1
BLINK = 16
LESSONS = ("ARROWS: WALK. WALK INTO A CRATE TO PUSH", "X: UNDO A MOVE   Z: HOLD TO RESTART")


def draw_thaw(ram: Memory) -> None:
    full = max(1, word(ram, at.THAW_FULL))
    left = min(full, word(ram, at.THAW))
    warning = left * 4 < full and ram[at.FRAME] // (BLINK // 2) % 2
    pyxel.rect(0, THAW_Y, SCREEN_WIDTH, 3, NIGHT)
    pyxel.rect(0, THAW_Y, left * SCREEN_WIDTH // full, 3, RED if warning else WAVE)


def draw_counts(ram: Memory) -> None:
    moves, par = ram[at.MOVES], ram[at.PAR]
    label(MOVES_X, TEXT_Y, f"MOVES {moves}", WHITE if moves <= par else RED, 1)
    label(PAR_X, TEXT_Y, f"PAR {par}", GREEN, 1)


def hint(ram: Memory) -> tuple[str, int] | None:
    if ram[at.REFUSED]:
        return "MOVE LIMIT! X: UNDO  Z: RESTART", RED
    if ram[at.MODE] == PLAY and stuck(ram):
        return "STUCK! X: UNDO  Z: HOLD TO RESTART", ROPE
    if in_endless(ram) or floe_index(ram) or room_index(ram) >= len(LESSONS):
        return None
    if room_index(ram) == 0 and ram[at.MOVES]:
        return None
    return LESSONS[room_index(ram)], WHITE


def draw_hint(ram: Memory) -> None:
    if ram[at.RESTART_HOLD]:
        pyxel.rect(0, SCREEN_HEIGHT - 2, ram[at.RESTART_HOLD] * SCREEN_WIDTH // RESTART_FRAMES, 2, ROPE)
    shown = hint(ram)
    if shown is not None:
        draw_card(FONT, HINT_Y, shown[0], (shown[1], INK))


def draw_hud(ram: Memory) -> None:
    pyxel.rect(0, 0, SCREEN_WIDTH, HUD_HEIGHT, INK)
    label(6, TEXT_Y, room_label(ram), WAVE if in_endless(ram) else ROPE, 1)
    draw_counts(ram)
    label(CLOCK_X, TEXT_Y, stopwatch(triple(ram, at.TIMER)), WHITE, 1)
    if in_endless(ram):
        draw_thaw(ram)
    draw_hint(ram)
