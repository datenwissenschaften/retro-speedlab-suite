from dataclasses import dataclass

RAMP_CAP = 12
ENDLESS_LAPS = 2
BASE_PACE = 268
PACE_STEP = 3


@dataclass(slots=True, frozen=True)
class Ramp:
    bumps: int
    half_width: int
    paces: tuple[int, int, int]
    wind: int
    slicks: int
    dunes: int
    pillars: int


def ramp_for(number: int) -> Ramp:
    level = min(number, RAMP_CAP)
    pace = BASE_PACE + level * PACE_STEP
    return Ramp(
        bumps=3 + level * 2 // 3,
        half_width=24 - level * 7 // RAMP_CAP,
        paces=(pace, pace + 6, pace - 4),
        wind=min(3, level // 3),
        slicks=min(2, (level + 1) // 4),
        dunes=min(2, max(0, level - 3) // 3),
        pillars=min(3, max(0, level - 6) // 2),
    )
