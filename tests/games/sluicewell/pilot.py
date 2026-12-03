from collections.abc import Callable
from dataclasses import dataclass

from retrospeedlab.games.shared.pad import buttons_of
from retrospeedlab.games.shared.ram import word
from retrospeedlab.games.sluicewell import cartridge
from retrospeedlab.games.sluicewell.codes import FALLING, JAM, OVER, PLAY
from retrospeedlab.games.sluicewell.layout import ACTIVE, MODE, ROWS_CLEARED, TOTAL_STONES, WATER
from retrospeedlab.games.sluicewell.skyline import bumpiness, heights, holes
from retrospeedlab.games.sluicewell.tuning import NOTCHES_PER_ROW, SLUICE_ROWS
from retrospeedlab.games.sluicewell.well import well_cells
from retrospeedlab.games.speedrun.common import Press
from retrospeedlab.games.speedrun.sluicewell import ACTIONS

PLACEMENTS = {name: press for name, press in ACTIONS.items() if name != "start"}
SETTLE_LIMIT = 240
JAMMED_SCORE = -1e9
CLEARED_SCORE = 1e9
ROW_WEIGHT = 76.0
SLUICE_WEIGHT = 120.0
HEIGHT_WEIGHT = 51.0
HOLE_WEIGHT = 36.0
BUMP_WEIGHT = 18.0
WATER_WEIGHT = 4.0
FRAME_WEIGHT = 0.5
NOTHING = buttons_of("")

Ram = bytearray
Done = Callable[[bytes], bool]


@dataclass(slots=True, frozen=True)
class Outcome:
    ram: bytes
    frames: list[str]


def press(ram: Ram, names: str) -> None:
    cartridge.step(ram, buttons_of(names))


def deciding(ram: bytes) -> bool:
    return ram[MODE] == PLAY and ram[ACTIVE] == FALLING


def settling(ram: Ram, stones: int) -> bool:
    return word(ram, TOTAL_STONES) == stones and ram[MODE] == PLAY


def simulate(ram: Ram, placement: Press) -> Outcome:
    trial = bytearray(ram)
    stones = word(trial, TOTAL_STONES)
    frames: list[str] = []
    for names in placement:
        if frames and not frames[-1] and not settling(trial, stones):
            return Outcome(bytes(trial), frames)
        press(trial, names)
        frames.append(names)
    while len(frames) < SETTLE_LIMIT and settling(trial, stones):
        press(trial, "")
        frames.append("")
    return Outcome(bytes(trial), frames)


def score(before: bytes, outcome: Outcome) -> float:
    after = outcome.ram
    if after[MODE] in (JAM, OVER):
        return JAMMED_SCORE
    if cartridge.level(after) != cartridge.level(before) or cartridge.won(after):
        return CLEARED_SCORE - len(outcome.frames)
    cells = well_cells(after)
    tops = heights(cells)
    rows = after[ROWS_CLEARED] - before[ROWS_CLEARED]
    return (
        rows * ROW_WEIGHT
        + (SLUICE_WEIGHT if rows >= SLUICE_ROWS else 0.0)
        - sum(tops) * HEIGHT_WEIGHT
        - holes(cells) * HOLE_WEIGHT
        - bumpiness(tops) * BUMP_WEIGHT
        - after[WATER] / NOTCHES_PER_ROW * WATER_WEIGHT
        - len(outcome.frames) * FRAME_WEIGHT
    )


def best(ram: Ram) -> Outcome:
    before = bytes(ram)
    outcomes = [simulate(ram, placement) for placement in PLACEMENTS.values()]
    return max(outcomes, key=lambda outcome: score(before, outcome))


def fly(ram: Ram, done: Done, limit: int) -> list[str]:
    presses: list[str] = []
    while not done(bytes(ram)) and len(presses) < limit:
        if not deciding(bytes(ram)):
            press(ram, "")
            presses.append("")
            continue
        chosen = best(ram)
        ram[:] = chosen.ram
        presses.extend(chosen.frames)
    return presses
