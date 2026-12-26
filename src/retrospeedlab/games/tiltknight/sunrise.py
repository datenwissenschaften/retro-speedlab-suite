from retrospeedlab.games.tiltknight.cast import HERO, WALK, act, blit, hearts, hero
from retrospeedlab.games.tiltknight.scenery import STREET_Y, dawn_sky, roofs
from retrospeedlab.games.tiltknight.street import LOW_WINDOW, SILL_X, SILL_Y, front, holding, lady

MORNING, FOUND = 4, 60


MORNING_MOVES = (
    hero(WALK, (-12, STREET_Y), (SILL_X, STREET_Y), (0, 40), 0),
    hero(("Sir Tatu",), (SILL_X, STREET_Y), (SILL_X, STREET_Y), (40, FOUND - 16), 0),
    hero(("Sir Tatu",), (SILL_X, STREET_Y), (SILL_X, STREET_Y), (FOUND - 16, FOUND + 16), 40),
    hero(("Sir Tatu",), (SILL_X, STREET_Y), (SILL_X, STREET_Y), (FOUND + 16, FOUND + 30), 0),
    hero(("Sir Tatu",), (SILL_X, STREET_Y), (SILL_X, STREET_Y), (FOUND + 30, FOUND + 46), 20),
    hero(("Sir Tatu",), (SILL_X, STREET_Y), (SILL_X, STREET_Y), (FOUND + 46, 255), 0),
)


def morning(clock: int) -> None:
    dawn_sky(0, STREET_Y, MORNING)
    roofs(STREET_Y, 0)
    front(LOW_WINDOW, 0.25)
    lady(LOW_WINDOW, "Mrs Puddick waves" if clock >= FOUND and clock // 16 % 2 else "Mrs Puddick")
    if clock < FOUND:
        blit("Loaf", SILL_X + 12, SILL_Y, False, HERO)
    for move in MORNING_MOVES:
        act(move, clock)
    if clock >= FOUND:
        holding(MORNING_MOVES, clock, "Loaf")
    hearts(SILL_X - 30, 150, clock - FOUND - 10, 4)
