import pyxel

from retrospeedlab.games.hushbeat.cast import HERO, PROP, blit, note
from retrospeedlab.games.hushbeat.palette import BONE, FOG, GOLD, INK, NIGHT, PINK, SLATE
from retrospeedlab.games.hushbeat.screens import ROOF_Y, draw_city, draw_sky
from retrospeedlab.games.hushbeat.themes import THEMES

BEAT = 15
SPIRE_LEFT, SPIRE_WIDTH, BALCONY_Y = 114, 28, 80
PODIUM = (SPIRE_LEFT + SPIRE_WIDTH // 2, BALCONY_Y)
BATON_HAND = (26, -22)
FLIGHT, RELEASE_EVERY = 44, 12
SOURCES = ((20, 160), (52, 140), (90, 170), (170, 150), (206, 135), (236, 160), (60, 175), (196, 172))
HIDEOUTS = ((2, 48, 132), (52, 46, 120), (102, 52, 142), (156, 46, 116), (206, 48, 128))
LOOT = ("Watch", "Painting", "Gold", "Tiara", "Egg")
REVEAL_EVERY, CROWN_FROM = 22, 128
CROWN_SPOT = (PODIUM[0], 40)


def spire(top: int) -> None:
    pyxel.rect(SPIRE_LEFT, top, SPIRE_WIDTH, ROOF_Y - top, NIGHT)
    pyxel.rectb(SPIRE_LEFT, top, SPIRE_WIDTH, ROOF_Y - top, SLATE)
    for y in range(top + 10, ROOF_Y - 8, 14):
        pyxel.rect(SPIRE_LEFT + 11, y, 6, 8, PINK)
    pyxel.rect(SPIRE_LEFT - 8, top, SPIRE_WIDTH + 16, 4, SLATE)


def stolen(clock: int) -> None:
    for index, source in enumerate(SOURCES * 2):
        flown = clock - 8 - index * RELEASE_EVERY
        if 0 <= flown < FLIGHT:
            x = source[0] + (PODIUM[0] - source[0]) * flown // FLIGHT
            y = source[1] + (PODIUM[1] - 40 - source[1]) * flown // FLIGHT
            note(x, y, (GOLD, BONE, PINK)[index % 3])


def conducted(clock: int) -> None:
    draw_sky(clock)
    draw_city(clock // BEAT)
    spire(BALCONY_Y)
    stolen(clock)
    blit("Maestro", PODIUM[0], PODIUM[1], False, HERO)
    swing = clock // BEAT % 2
    blit("Baton", PODIUM[0] + BATON_HAND[0], PODIUM[1] + BATON_HAND[1] - swing * 10, bool(swing), HERO)


def hideout(index: int, clock: int) -> None:
    left, width, top = HIDEOUTS[index]
    theme = THEMES[index]
    pyxel.rect(left, top, width, ROOF_Y - top, theme.wall_face[0])
    pyxel.rect(left, top, width, 4, theme.trim)
    for x in range(left + 4, left + width - 4, 8):
        pyxel.line(x, top + 6, x, ROOF_Y - 1, theme.wall_face[1])
    shown = clock - REVEAL_EVERY * index
    middle = left + width // 2
    pyxel.rect(middle - 12, top + 14, 24, 24, INK)
    if shown < 0:
        return
    pyxel.rectb(middle - 12, top + 14, 24, 24, theme.accent)
    blit(LOOT[index], middle, top + 34, False, PROP)
    if shown < 16:
        pyxel.circb(middle, top + 26, 8 + shown, theme.accent)
    if (clock + index * 7) % 40 < 4:
        pyxel.pset(middle + 5, top + 20, BONE)


def hideouts(clock: int) -> None:
    draw_sky(clock)
    spire(CROWN_SPOT[1] + 6)
    for index in range(len(HIDEOUTS)):
        hideout(index, clock)
    pyxel.rect(0, ROOF_Y, pyxel.width, pyxel.height - ROOF_Y, NIGHT)
    pyxel.line(0, ROOF_Y, pyxel.width, ROOF_Y, SLATE)
    if clock < CROWN_FROM:
        return
    glow = 12 + clock // 6 % 3
    pyxel.dither(0.4)
    pyxel.circ(CROWN_SPOT[0], CROWN_SPOT[1] - 6, glow, GOLD)
    pyxel.dither(1.0)
    blit("Crown", CROWN_SPOT[0], CROWN_SPOT[1] + 2, False, PROP)
    turn = (clock - CROWN_FROM) * 6
    note(CROWN_SPOT[0] + round(pyxel.cos(turn) * 18), CROWN_SPOT[1] - 6 + round(pyxel.sin(turn) * 8), FOG)
