import pyxel

from retrospeedlab.games.shared.lab import draw_bricks
from retrospeedlab.games.tiltknight.actorsview import CONFETTI_COLORS
from retrospeedlab.games.tiltknight.cast import HERO, blit, roll
from retrospeedlab.games.tiltknight.draw import big_text
from retrospeedlab.games.tiltknight.palette import BROWN, GOLD, INK, NIGHT, RED, SLATE, TAN
from retrospeedlab.games.tiltknight.scenery import STONE_INK, night_sky, roofs
from retrospeedlab.games.tiltknight.tyrant import ANGRY, ASLEEP, CRACK, DIZZY, draw_tyrant, rings

SWING = 4
SWAY = 14
PEAK = 90 // SWING
ARCH_LEFT, ARCH_RIGHT, ARCH_TOP, ARCH_BOTTOM = 92, 164, 96, 142
CRACKS_AT, SILENT_AT, CONFETTI = 40, 100, 24


def bongs(clock: int) -> int:
    return (clock + PEAK) // (2 * PEAK)


def tower_top(clock: int) -> None:
    sway = round(pyxel.sin(clock * SWING) * SWAY)
    since = (clock - PEAK) % (2 * PEAK)
    if since < 4:
        pyxel.camera(since % 2 * 2 - 1, 0)
    night_sky(0, 200, clock)
    roofs(200, bongs(clock) * 2)
    draw_bricks(STONE_INK, 80, 60, 176, 200)
    pyxel.tri(74, 62, 182, 62, 128, 14, RED)
    pyxel.circ(128, 14, 3, GOLD)
    pyxel.rect(ARCH_LEFT, ARCH_TOP, ARCH_RIGHT - ARCH_LEFT, ARCH_BOTTOM - ARCH_TOP, NIGHT)
    pyxel.circ(128, ARCH_TOP, (ARCH_RIGHT - ARCH_LEFT) // 2, NIGHT)
    pyxel.rect(ARCH_LEFT - 4, 74, ARCH_RIGHT - ARCH_LEFT + 8, 5, BROWN)
    pyxel.line(128, 78, 128 + sway, 88, INK)
    draw_tyrant(128 + sway, 104, 2, ANGRY, 0)
    pyxel.rect(ARCH_LEFT - 6, ARCH_BOTTOM, ARCH_RIGHT - ARCH_LEFT + 12, 5, SLATE)
    rings(128 + sway, 104, since)
    if since < 20:
        big_text(214, 70 - since, "BONG!", (GOLD, INK), 2)
        big_text(42, 90 - since, "BONG!", (GOLD, INK), 1)


def confetti(clock: int) -> None:
    for bit in range(CONFETTI):
        fall = (clock * 2 + bit * 37) % 150
        x = (bit * 53 + round(pyxel.sin(fall * 5 + bit * 40) * 6)) % pyxel.width
        pyxel.rect(x, 40 + fall, 2, 2, CONFETTI_COLORS[bit % len(CONFETTI_COLORS)])


def cracked(clock: int) -> None:
    pyxel.cls(INK)
    draw_bricks(STONE_INK, 0, 40, pyxel.width, 172)
    for window in (36, 220):
        pyxel.rect(window - 12, 70, 24, 60, NIGHT)
        pyxel.circ(window, 70, 12, NIGHT)
    pyxel.rect(0, 46, pyxel.width, 6, BROWN)
    shake = (clock % 2 * 2 - 1) * 3 if clock < CRACKS_AT else 0
    sag = min(8, max(0, clock - SILENT_AT) // 4)
    face = ANGRY if clock < CRACKS_AT else DIZZY if clock < SILENT_AT else ASLEEP
    crack = min(len(CRACK) - 1, clock * len(CRACK) // CRACKS_AT)
    draw_tyrant(128 + shake, 104 + sag, 3, face, crack)
    if CRACKS_AT <= clock < CRACKS_AT + 4:
        pyxel.dither(0.3)
        pyxel.rect(0, 40, pyxel.width, 200, GOLD)
        pyxel.dither(1.0)
    pyxel.rect(0, 172, pyxel.width, 68, BROWN)
    for y in range(176, pyxel.height, 8):
        pyxel.line(0, y, pyxel.width, y, TAN if y == 176 else INK)
    if clock >= CRACKS_AT:
        confetti(clock - CRACKS_AT)
    if clock < 60:
        x = 40 + clock * 8 // 3
        y = 172 - abs(round(pyxel.sin(clock * 9) * 24))
        roll(x, y, clock, HERO)
        return
    hop = max(0, round(pyxel.sin((clock - 60) * 6) * 14)) if clock < 150 else 0
    blit("Sir Tatu", 200, 172 - hop, False, HERO)
