import time

from retrospeedlab.games.caromfist import cartridge
from retrospeedlab.games.caromfist.layout import HEALTH
from retrospeedlab.games.caromfist.tuning import FULL_HEALTH
from tests.games.caromfist.helpers import engaged
from tests.games.caromfist.pilot import BUTTONS, brawl

TIMED_FRAMES = 1500
FRAME_BUDGET = 0.0015


def test_a_brawl_frame_steps_fast() -> None:
    ram = engaged()
    presses: list[tuple[bool, ...]] = []
    for _ in range(TIMED_FRAMES):
        presses.append(BUTTONS[brawl(ram)])
        ram[HEALTH] = FULL_HEALTH
        cartridge.step(ram, presses[-1])
    ram = engaged()
    started = time.perf_counter()
    for buttons in presses:
        ram[HEALTH] = FULL_HEALTH
        cartridge.step(ram, buttons)

    assert (time.perf_counter() - started) / TIMED_FRAMES < FRAME_BUDGET
