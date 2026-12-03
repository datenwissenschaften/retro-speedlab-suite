from retrospeedlab.games.cinderhook.bellows_yard import BELLOWS_YARD
from retrospeedlab.games.cinderhook.douser_spire import DOUSER_SPIRE
from retrospeedlab.games.cinderhook.gutterworks import GUTTERWORKS
from retrospeedlab.games.cinderhook.kiln_roofs import KILN_ROOFS
from retrospeedlab.games.cinderhook.lantern_lane import LANTERN_LANE
from retrospeedlab.games.cinderhook.layout import STAGE
from retrospeedlab.games.cinderhook.storm_belfry import STORM_BELFRY
from retrospeedlab.games.cinderhook.terrain import Course, check_course, encored
from retrospeedlab.games.shared.ram import Memory

OPENINGS: tuple[Course, ...] = (KILN_ROOFS, LANTERN_LANE, GUTTERWORKS, BELLOWS_YARD, STORM_BELFRY)
ENCORE_STARTS = (16, 8, 14, 4, 4)
STAGES: tuple[Course, ...] = (
    *(check_course(encored(opening, start)) for opening, start in zip(OPENINGS, ENCORE_STARTS, strict=True)),
    check_course(DOUSER_SPIRE),
)
BOSS_STAGE = len(STAGES) - 1


def in_boss_stage(ram: Memory) -> bool:
    return ram[STAGE] == BOSS_STAGE
