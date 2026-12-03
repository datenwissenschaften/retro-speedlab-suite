import pyxel

from retrospeedlab.games.caromfist.palette import (
    BARK,
    BRASS,
    CORAL,
    FOG,
    INK,
    NIGHT,
    RUST,
    SLATE,
    STEEL,
    WHITE,
    WOOD,
    Theme,
)
from retrospeedlab.games.caromfist.tuning import BELT_TOP, SCREEN_WIDTH

GROUND = BELT_TOP - 22
CURB_BOTTOM = BELT_TOP - 12
BOLLARD_EVERY = 48
FLAP = 16
BEAM_TURN = 8
LAMP_GLOW = 0.3


def scroll(street: int, rate: int, period: int) -> int:
    return street // rate % period


def repeats(street: int, rate: int, period: int) -> range:
    shift = scroll(street, rate, period)
    return range(-shift - period, SCREEN_WIDTH + period, period)


def roof(left: int, top: int, width: int, rise: int, color: int, edge: int) -> None:
    pyxel.tri(left, top, left + width - 1, top, left + width // 2, top - rise, color)
    pyxel.line(left, top, left + width // 2, top - rise, edge)
    pyxel.line(left + width // 2, top - rise, left + width - 1, top, edge)


def windows(left: int, top: int, width: int, rows: int, color: int) -> None:
    for row in range(rows):
        for x in range(left + 5, left + width - 7, 9):
            pyxel.rect(x, top + 6 + row * 11, 4, 6, color)


def netlofts(street: int, frame: int, theme: Theme) -> None:
    for index, x in enumerate(repeats(street, 2, 64)):
        height = 62 + (x // 64 + index) % 2 * 10
        top = GROUND - height
        pyxel.rect(x, top, 36, height, theme.building)
        roof(x, top, 36, 14, theme.building, theme.trim)
        windows(x, top, 36, 3, theme.window)
        pyxel.rect(x + 13, GROUND - 18, 10, 18, theme.trim)
        pole = x + 50
        pyxel.line(pole, GROUND - 46, pole, GROUND, BARK)
        for strand in range(0, 26, 4):
            pyxel.line(pole - 14, GROUND - 44 + strand, pole, GROUND - 44 + strand + 4, FOG)
            pyxel.line(pole - 14 + strand // 2, GROUND - 44, pole - 14 + strand // 2, GROUND - 18, FOG)


def ropewalk(street: int, frame: int, theme: Theme) -> None:
    for x in repeats(street, 2, 176):
        pyxel.rect(x, GROUND - 40, 150, 40, theme.building)
        pyxel.rect(x - 2, GROUND - 44, 154, 5, theme.trim)
        windows(x, GROUND - 40, 150, 1, theme.window)
        spool = x + 162
        pyxel.circ(spool, GROUND - 14, 13, WOOD)
        for ring in (11, 8, 5):
            pyxel.circb(spool, GROUND - 14, ring, BARK)
        pyxel.circ(spool, GROUND - 14, 2, BRASS)
        pyxel.elli(x + 118, GROUND - 8, 22, 8, BRASS)
        pyxel.ellib(x + 118, GROUND - 8, 22, 8, BARK)


def market(street: int, frame: int, theme: Theme) -> None:
    for x in repeats(street, 2, 128):
        pyxel.rect(x, GROUND - 70, 120, 48, theme.building)
        roof(x, GROUND - 70, 120, 16, theme.building, theme.trim)
        windows(x, GROUND - 70, 120, 1, theme.window)
        for stall in (x + 8, x + 66):
            pyxel.rect(stall, GROUND - 16, 46, 16, WOOD)
            pyxel.line(stall, GROUND - 16, stall + 45, GROUND - 16, BARK)
            for stripe in range(0, 46, 8):
                pyxel.rect(stall + stripe, GROUND - 30, 4, 8, CORAL)
                pyxel.rect(stall + stripe + 4, GROUND - 30, 4, 8, WHITE)
            for fish in range(stall + 6, stall + 42, 10):
                pyxel.line(fish, GROUND - 22, fish, GROUND - 18, STEEL)
                pyxel.tri(fish - 2, GROUND - 18, fish + 2, GROUND - 18, fish, GROUND - 15, STEEL)


def drydock(street: int, frame: int, theme: Theme) -> None:
    for x in repeats(street, 2, 256):
        keel = GROUND - 8
        pyxel.rect(x + 20, keel - 54, 180, 40, RUST)
        pyxel.tri(x + 200, keel - 54, x + 236, keel - 54, x + 200, keel - 14, RUST)
        pyxel.tri(x + 20, keel - 14, x + 200, keel - 14, x + 40, keel, RUST)
        pyxel.tri(x + 200, keel - 14, x + 40, keel, x + 190, keel, RUST)
        pyxel.line(x + 20, keel - 44, x + 230, keel - 44, BRASS)
        for rivet in range(x + 26, x + 196, 6):
            pyxel.pset(rivet, keel - 50, NIGHT)
            pyxel.pset(rivet, keel - 20, NIGHT)
        pyxel.rect(x + 90, keel - 80, 16, 26, theme.building)
        pyxel.rect(x + 90, keel - 80, 16, 4, CORAL)
        for pole in range(x + 10, x + 240, 40):
            pyxel.line(pole, keel - 64, pole, GROUND, theme.trim)
        for deck in (keel - 60, keel - 30):
            pyxel.line(x + 10, deck, x + 230, deck, theme.trim)


def lamp_quay(street: int, frame: int, theme: Theme) -> None:
    tower = SCREEN_WIDTH - 40 - scroll(street, 6, SCREEN_WIDTH + 80) + 80
    pyxel.tri(tower - 8, GROUND - 20, tower + 8, GROUND - 20, tower, GROUND - 90, theme.building)
    pyxel.rect(tower - 5, GROUND - 96, 11, 8, BRASS)
    pyxel.dither(LAMP_GLOW)
    beam = frame // BEAM_TURN % 4
    pyxel.tri(tower, GROUND - 92, tower - 60 + beam * 40, GROUND - 120, tower - 50 + beam * 40, GROUND - 70, BRASS)
    pyxel.dither(1.0)
    for x in repeats(street, 2, 96):
        pyxel.rect(x, GROUND - 46, 70, 46, theme.building)
        roof(x, GROUND - 46, 70, 10, theme.building, theme.trim)
        windows(x, GROUND - 46, 70, 2, theme.window)
    for x in repeats(street, 1, 64):
        pyxel.dither(LAMP_GLOW)
        pyxel.circ(x, GROUND - 40, 10, BRASS)
        pyxel.dither(1.0)
        pyxel.line(x, GROUND - 38, x, GROUND, INK)
        pyxel.rect(x - 2, GROUND - 42, 5, 4, BRASS)


def harbor_office(street: int, frame: int, theme: Theme) -> None:
    for x in repeats(street, 2, 160):
        pyxel.rect(x, GROUND - 64, 132, 64, theme.building)
        pyxel.rect(x - 4, GROUND - 68, 140, 5, theme.trim)
        for column in range(x + 6, x + 128, 18):
            pyxel.rect(column, GROUND - 60, 4, 60, SLATE)
        windows(x + 10, GROUND - 64, 112, 3, theme.window)
        clock = x + 66
        pyxel.rect(clock - 12, GROUND - 98, 24, 32, theme.building)
        roof(clock - 14, GROUND - 98, 28, 12, theme.trim, SLATE)
        pyxel.circ(clock, GROUND - 84, 7, WHITE)
        pyxel.line(clock, GROUND - 84, clock, GROUND - 89, INK)
        pyxel.line(clock, GROUND - 84, clock + 3, GROUND - 84, INK)
        wave = frame // FLAP % 2
        pyxel.line(x + 130, GROUND - 100, x + 130, GROUND - 68, FOG)
        pyxel.rect(x + 131, GROUND - 100 + wave, 12, 7, CORAL)


SKYLINES = (netlofts, ropewalk, market, drydock, lamp_quay, harbor_office)


def bollards(street: int) -> None:
    for x in repeats(street, 1, BOLLARD_EVERY):
        pyxel.rect(x - 3, GROUND + 1, 7, CURB_BOTTOM - GROUND - 2, NIGHT)
        pyxel.rect(x - 4, GROUND, 9, 3, STEEL)
        pyxel.line(x - 2, GROUND + 4, x + 2, GROUND + 4, BRASS)
