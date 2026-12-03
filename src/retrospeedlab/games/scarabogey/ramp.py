from dataclasses import dataclass

RAMP_CAP = 12
PERCENT = 100


@dataclass(slots=True, frozen=True)
class Ramp:
    rooms: int
    gate_hazard: int
    water: bool
    narrow: int
    sand: int
    slope: int
    uphill: int
    pins: int
    pond: int


def ramp_for(number: int) -> Ramp:
    level = min(number, RAMP_CAP)
    return Ramp(
        rooms=3 + level * 5 // RAMP_CAP,
        gate_hazard=min(60, level * 6),
        water=level >= 3,
        narrow=0 if level < 5 else min(50, (level - 4) * 8),
        sand=0 if level < 2 else 35,
        slope=0 if level < 3 else min(45, (level - 2) * 6),
        uphill=0 if level < 8 else 40,
        pins=0 if level < 4 else min(60, (level - 3) * 10),
        pond=0 if level < 5 else 30,
    )
