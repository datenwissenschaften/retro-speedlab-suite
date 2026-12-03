from dataclasses import dataclass

from retrospeedlab.games.zenith_rush import waves
from retrospeedlab.games.zenith_rush.formations import Wave


@dataclass(slots=True, frozen=True)
class Stage:
    name: str
    motto: str
    theme: int
    length: int
    boss: int
    waves: Wave


STAGES = (
    Stage("Dawn Shelf", "First light. Learn the ring", 0, 2600, 0, waves.DAWN_SHELF),
    Stage("Laser Lattice", "Send their shots into the fences", 1, 2700, 1, waves.LASER_LATTICE),
    Stage("Shell Reef", "Shells only crack on their own shots", 2, 2750, 2, waves.SHELL_REEF),
    Stage("Ion Storm", "Parry the lightning itself", 3, 2800, 3, waves.ION_STORM),
    Stage("Orbit Yard", "One mine pops, then the next", 4, 2800, 4, waves.ORBIT_YARD),
    Stage("Zenith Gate", "The top of the sky is guarded", 5, 640, 5, waves.ZENITH_GATE),
)
FINAL_LEVEL = len(STAGES) - 1
